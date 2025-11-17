#!/usr/bin/env python3
"""Utilities for detecting resume chunk changes via hashing."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List

import pandas as pd


def _ensure_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def compute_talent_signatures(chunk_csv: Path) -> Dict[str, Dict[str, object]]:
    """Return a deterministic hash summary for each talent's chunks."""

    if not chunk_csv.exists():
        raise FileNotFoundError(f"Chunk CSV not found: {chunk_csv}")

    df = pd.read_csv(chunk_csv).fillna("")
    if df.empty:
        return {}

    required_cols = {"talent_id", "chunk_id", "text_chunk"}
    missing = required_cols - set(df.columns)
    if missing:
        missing_cols = ", ".join(sorted(missing))
        raise ValueError(f"Chunk CSV is missing required columns: {missing_cols}")

    signatures: Dict[str, Dict[str, object]] = {}
    for talent_id, group in df.groupby("talent_id"):
        chunk_ids: List[str] = []
        texts: List[str] = []
        for chunk_id, text in zip(group["chunk_id"], group["text_chunk"]):
            cid = str(chunk_id).strip()
            if cid:
                chunk_ids.append(cid)
            texts.append(str(text))

        joined_ids = "|".join(chunk_ids)
        joined_text = "\n".join(texts)
        signatures[str(talent_id)] = {
            "chunk_hash": hashlib.sha256(joined_ids.encode("utf-8")).hexdigest(),
            "content_hash": hashlib.sha256(joined_text.encode("utf-8")).hexdigest(),
            "chunk_count": len(chunk_ids),
        }

    return signatures


def load_signatures(path: Path) -> Dict[str, Dict[str, object]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(key): value for key, value in data.items() if isinstance(value, dict)}


def save_signatures(path: Path, signatures: Dict[str, Dict[str, object]]) -> None:
    _ensure_dir(path)
    path.write_text(json.dumps(signatures, ensure_ascii=False, indent=2))


def diff_signatures(
    old: Dict[str, Dict[str, object]],
    new: Dict[str, Dict[str, object]],
) -> set[str]:
    changed: set[str] = set()
    for talent_id, signature in new.items():
        if old.get(talent_id) != signature:
            changed.add(talent_id)
    for talent_id in old:
        if talent_id not in new:
            changed.add(talent_id)
    return changed


def read_pending_ids(path: Path) -> List[str]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict):
        items = data.get("pending", [])
    elif isinstance(data, list):
        items = data
    else:
        return []
    return [str(item).strip() for item in items if str(item).strip()]


def write_pending_ids(path: Path, ids: Iterable[str]) -> List[str]:
    deduped = sorted({tid for tid in ids if tid})
    payload = {
        "pending": deduped,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _ensure_dir(path)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    return deduped


def append_pending_ids(path: Path, new_ids: Iterable[str]) -> List[str]:
    existing = set(read_pending_ids(path))
    combined = existing | {item for item in new_ids if item}
    if not combined and not path.exists():
        _ensure_dir(path)
        path.write_text(
            json.dumps(
                {"pending": [], "updated_at": datetime.now(timezone.utc).isoformat()},
                ensure_ascii=False,
                indent=2,
            )
        )
        return []
    return write_pending_ids(path, combined)
