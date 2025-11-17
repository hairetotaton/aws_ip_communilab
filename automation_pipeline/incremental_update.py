#!/usr/bin/env python3
"""Incremental FAISS vector index updater.

This worker refreshes only the embeddings that belong to the talent IDs listed
in a pending queue (or provided via CLI). It performs the following steps:

1. Acquire an advisory file lock to avoid concurrent writers.
2. Read the pending list and load the latest chunk CSV (`interpreter_chunks.csv`).
3. Convert the affected rows into LangChain ``Document`` objects.
4. Load the existing LangChain FAISS store, delete outdated chunks, and insert
   freshly embedded documents via Ollama.
5. Persist the FAISS artifacts, update the manifest, and clear the processed
   talent IDs from the pending queue.

The script is designed to be chained after ``run_pipeline.py`` (with
``--skip-faiss-build``) so that Step 4's chunk CSV stays current while the
heavy embedding step runs incrementally.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence

try:  # POSIX-only advisory lock, falls back to no-op on Windows
    import fcntl  # type: ignore
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None

import pandas as pd
from langchain.docstore.document import Document
from langchain_community.vectorstores import FAISS

try:
    from automation_pipeline.step4_chunk_and_embed import OllamaEmbeddings
except ModuleNotFoundError:  # pragma: no cover - script execution fallback
    from step4_chunk_and_embed import OllamaEmbeddings  # type: ignore


DEFAULT_PENDING = Path(".cache/pending_updates.json")
DEFAULT_LOCK = Path("automation_pipeline/.locks/vector.lock")

@dataclass(frozen=True)
class PendingPayload:
    ids: list[str]


class FileLock:
    """Simple advisory file lock using ``fcntl`` when available."""

    def __init__(self, path: Path, default_timeout: float | None = 30.0) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh: object | None = None
        self._default_timeout = default_timeout

    def acquire(self, timeout: float | None = None) -> None:
        timeout = self._default_timeout if timeout is None else timeout
        start = time.time()
        handle = open(self.path, "w+")
        if fcntl is None:
            logging.warning("fcntl not available; lock is advisory only.")
            self._fh = handle
            return
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                handle.write(str(os.getpid()))
                handle.flush()
                self._fh = handle
                return
            except BlockingIOError:
                if timeout is not None and (time.time() - start) > timeout:
                    handle.close()
                    raise TimeoutError(
                        f"Failed to acquire lock at {self.path} within {timeout}s"
                    )
                time.sleep(0.3)

    def release(self) -> None:
        handle = self._fh
        if handle is None:
            return
        if fcntl is not None:
            fcntl.flock(handle, fcntl.LOCK_UN)
        handle.close()
        self._fh = None

    def __enter__(self) -> "FileLock":
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # noqa: ANN001 - contextmgr proto
        self.release()


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Incremental FAISS update worker")
    parser.add_argument("--chunk-csv", default="interpreter_chunks.csv")
    parser.add_argument("--faiss-dir", default="faiss_ollama_index")
    parser.add_argument("--faiss-index-name", default="index")
    parser.add_argument("--manifest-path", default=None)
    parser.add_argument("--pending-file", default=str(DEFAULT_PENDING))
    parser.add_argument("--lock-file", default=str(DEFAULT_LOCK))
    parser.add_argument("--talent-id", action="append", dest="talent_ids")
    parser.add_argument("--ollama-host", default=os.environ.get("OLLAMA_HOST", "http://54.80.195.41:11434"))
    parser.add_argument("--ollama-model", default=os.environ.get("OLLAMA_MODEL", "bge-m3"))
    parser.add_argument("--ollama-timeout", type=float, default=60.0)
    parser.add_argument("--ollama-max-retries", type=int, default=3)
    parser.add_argument("--lock-timeout", type=float, default=60.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args(argv)


def read_pending_file(path: Path) -> PendingPayload:
    if not path.exists():
        return PendingPayload([])
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in pending file {path}: {exc}") from exc
    ids: list[str]
    if isinstance(data, dict):
        pending = data.get("pending", [])
        if isinstance(pending, list):
            ids = [str(item).strip() for item in pending if str(item).strip()]
        else:
            raise ValueError(f"pending field must be a list in {path}")
    elif isinstance(data, list):
        ids = [str(item).strip() for item in data if str(item).strip()]
        data = {"pending": ids}
    else:
        raise ValueError(f"Unsupported JSON structure in {path}")
    return PendingPayload(ids)


def write_pending_file(path: Path, ids: Iterable[str]) -> None:
    payload = {
        "pending": sorted({tid for tid in ids if tid}),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))


def load_chunk_rows(chunk_csv: Path, target_ids: set[str]) -> pd.DataFrame:
    if not chunk_csv.exists():
        raise FileNotFoundError(f"Chunk CSV not found: {chunk_csv}")
    df = pd.read_csv(chunk_csv).fillna("")
    if "talent_id" not in df.columns:
        raise ValueError("Chunk CSV is missing 'talent_id' column")
    if not target_ids:
        return df.iloc[0:0]
    df["talent_id"] = df["talent_id"].astype(str)
    return df[df["talent_id"].isin(target_ids)].copy()


def build_documents(rows: pd.DataFrame) -> list[Document]:
    documents: dict[str, Document] = {}
    for _, row in rows.iterrows():
        chunk_id = str(row.get("chunk_id", "")).strip()
        talent_id = str(row.get("talent_id", "")).strip()
        if not chunk_id or not talent_id:
            continue
        content = str(row.get("text_chunk", "")).strip()
        if not content:
            continue
        clients = str(row.get("unique_clients", "")).strip()
        if clients:
            content = f"{content}\nClients: {clients}"
        metadata = {
            "chunk_id": chunk_id,
            "talent_id": talent_id,
            "industry": row.get("industry", ""),
        }
        documents[chunk_id] = Document(page_content=content, metadata=metadata)
    return list(documents.values())


def load_vector_store(
    faiss_dir: Path,
    index_name: str,
    embeddings: OllamaEmbeddings,
) -> FAISS:
    if not faiss_dir.exists():
        raise FileNotFoundError(
            f"FAISS directory not found: {faiss_dir}. Run the full pipeline once before incremental updates."
        )
    return FAISS.load_local(
        folder_path=str(faiss_dir),
        index_name=index_name,
        embeddings=embeddings,
        allow_dangerous_deserialization=True,
    )


def map_chunk_to_doc_id(store: FAISS, chunk_ids: set[str]) -> dict[str, str]:
    docstore = getattr(store.docstore, "_dict", None)
    if not isinstance(docstore, dict):
        raise ValueError("Docstore implementation is not supported for chunk lookup.")
    mapping: dict[str, str] = {}
    for doc_id, document in docstore.items():
        chunk_id = str(document.metadata.get("chunk_id", "")).strip()
        if chunk_id and chunk_id in chunk_ids:
            mapping[chunk_id] = doc_id
    return mapping


def map_talent_to_doc_ids(store: FAISS, talent_ids: set[str]) -> dict[str, list[str]]:
    docstore = getattr(store.docstore, "_dict", None)
    if not isinstance(docstore, dict):
        raise ValueError("Docstore implementation is not supported for talent lookup.")
    mapping: dict[str, list[str]] = {tid: [] for tid in talent_ids}
    for doc_id, document in docstore.items():
        talent_id = str(document.metadata.get("talent_id", "")).strip()
        if talent_id and talent_id in talent_ids:
            mapping.setdefault(talent_id, []).append(doc_id)
    return mapping


def delete_chunks(store: FAISS, doc_ids: list[str]) -> int:
    if not doc_ids:
        return 0
    store.delete(ids=doc_ids)
    return len(doc_ids)


def add_documents(store: FAISS, documents: list[Document]) -> int:
    if not documents:
        return 0
    texts = [doc.page_content for doc in documents]
    metadatas = [doc.metadata for doc in documents]
    ids = [doc.metadata.get("chunk_id") or doc.metadata.get("talent_id") for doc in documents]
    store.add_texts(texts=texts, metadatas=metadatas, ids=ids)
    return len(documents)


def update_manifest(
    path: Path,
    store: FAISS,
    talents: Sequence[str],
    added: int,
    deleted: int,
    model: str,
    host: str,
) -> None:
    payload: dict
    if path.exists():
        try:
            payload = json.loads(path.read_text())
        except json.JSONDecodeError:
            payload = {}
    else:
        payload = {}
    payload.update(
        {
            "model": model,
            "host": host,
            "num_chunks": len(getattr(store.docstore, "_dict", {})),
            "last_incremental_run": datetime.now(timezone.utc).isoformat(),
            "last_incremental_talents": sorted(set(talents)),
            "last_incremental_summary": {
                "added_chunks": added,
                "deleted_chunks": deleted,
            },
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))


def run_worker(args: argparse.Namespace) -> None:
    configure_logging(args.verbose)

    manual_ids = [tid.strip() for tid in args.talent_ids or [] if tid.strip()]
    use_pending_file = not manual_ids
    pending_path = Path(args.pending_file)
    pending_payload = read_pending_file(pending_path) if use_pending_file else PendingPayload([])
    target_ids = sorted(set(manual_ids or pending_payload.ids))
    if not target_ids:
        logging.info("No pending talent IDs. Nothing to do.")
        return

    chunk_csv = Path(args.chunk_csv)
    faiss_dir = Path(args.faiss_dir)
    if args.manifest_path:
        manifest_path = Path(args.manifest_path)
        if not manifest_path.is_absolute():
            manifest_path = Path.cwd() / manifest_path
    else:
        manifest_path = faiss_dir / "manifest.json"

    lock_path = Path(args.lock_file)
    lock = FileLock(lock_path, default_timeout=args.lock_timeout)
    logging.info("Acquiring lock at %s", lock_path)
    lock.acquire()
    try:
        chunk_rows = load_chunk_rows(chunk_csv, set(target_ids))
        available_ids = sorted(set(chunk_rows["talent_id"].unique())) if not chunk_rows.empty else []
        missing_ids = sorted(set(target_ids) - set(available_ids))
        if missing_ids:
            logging.warning("Chunk CSV missing entries for: %s", ", ".join(missing_ids))

        documents = build_documents(chunk_rows)
        requires_store = bool(documents) or bool(missing_ids)
        if not requires_store:
            logging.info("No chunk documents or deletions required. Processed talents: %s", ", ".join(target_ids))
            if use_pending_file:
                remaining = set(pending_payload.ids)
                remaining -= set(target_ids)
                write_pending_file(pending_path, remaining)
            return

        embeddings = OllamaEmbeddings(
            model=args.ollama_model,
            host=args.ollama_host,
            timeout=args.ollama_timeout,
            max_retries=args.ollama_max_retries,
        )
        store = load_vector_store(faiss_dir, args.faiss_index_name, embeddings)

        chunk_ids = {str(doc.metadata.get("chunk_id")) for doc in documents if doc.metadata.get("chunk_id")}
        doc_ids_to_delete = set()
        if chunk_ids:
            mapping = map_chunk_to_doc_id(store, chunk_ids)
            doc_ids_to_delete.update(mapping.values())

        if missing_ids:
            talent_doc_map = map_talent_to_doc_ids(store, set(missing_ids))
            for doc_list in talent_doc_map.values():
                doc_ids_to_delete.update(doc_list)

        deleted = 0
        added = 0

        logging.info(
            "Prepared %d documents across %d talents (pending deletions=%d, missing=%d)",
            len(documents),
            len(available_ids),
            len(doc_ids_to_delete),
            len(missing_ids),
        )
        if args.dry_run:
            logging.info("Dry run enabled; skipping FAISS mutation.")
        else:
            deleted = delete_chunks(store, sorted(doc_ids_to_delete))
            if deleted:
                logging.info("Deleted %d existing chunks", deleted)
            added = add_documents(store, documents)
            if added:
                logging.info("Inserted %d updated chunks", added)
            if deleted or added:
                store.save_local(str(faiss_dir), args.faiss_index_name)
                update_manifest(
                    manifest_path,
                    store,
                    available_ids,
                    added,
                    deleted,
                    model=args.ollama_model,
                    host=args.ollama_host,
                )

        if use_pending_file:
            processed = set(available_ids) | set(missing_ids)
            remaining = set(read_pending_file(pending_path).ids)
            remaining -= processed
            write_pending_file(pending_path, remaining)

        logging.info(
            "Incremental update complete | talents=%d | added=%d | deleted=%d",
            len(processed),
            added,
            deleted,
        )
    finally:
        lock.release()


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    try:
        run_worker(args)
    except Exception as exc:  # noqa: BLE001
        logging.error("Incremental update failed: %s", exc)
        raise


if __name__ == "__main__":
    main(sys.argv[1:])
