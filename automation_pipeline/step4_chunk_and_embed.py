#!/usr/bin/env python3
"""Build interpreter chunks/metadata and generate FAISS embeddings."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Dict, Iterable, List, Sequence

import pandas as pd
import requests
from langchain.docstore.document import Document
from langchain.embeddings.base import Embeddings
from langchain_community.vectorstores import FAISS


PJT_COLUMN_MAPPING = {
    "pjt_it": "IT/기술/통신",
    "pjt_hr": "노동/노무/인사/HR",
    "pjt_law": "법률/규제/행정",
    "pjt_ship": "조선/해양/물류",
    "pjt_finance": "금융/경제/보험/회계/세무",
    "pjt_ipo": "IPO/IR/투자자관계/증권상장",
    "pjt_energy": "에너지/자원/환경/기후",
    "pjt_semicon": "반도체/디스플레이/전자",
    "pjt_blockchain": "블록체인/가상자산/핀테크",
    "pjt_medical": "의료/제약/보건/바이오",
    "pjt_food": "식품/농업/F&B",
    "pjt_consumer": "소비재/유통/리테일/마케팅",
    "pjt_construction": "건설/건축/인프라",
    "pjt_defense": "국방/안보/방위산업/무기",
    "pjt_auto": "자동차/모빌리티/항공우주",
    "pjt_politics": "외교/정치/국제관계/북한",
    "pjt_battery": "배터리/전기화학/소재",
    "pjt_culture": "문화/엔터/미디어/스포츠",
}

SPECIALTY_KEYWORDS = {
    "has_medical_expertise": ["간호사", "registered nurse", "rn ", "병원 상주", "의료원", "medical", "clinic"],
    "has_legal_experience": ["법무팀", "legal", "법률", "로펌", "law firm", "법무부"],
    "has_semiconductor_experience": ["반도체", "semiconductor", "asml", "fab", "웨이퍼", "foundry"],
    "has_defense_experience": ["연합사", "주한미군", "안보", "군사", "방위", "defense", "사령부"],
    "has_top_tier_diplomacy": ["정상회의", "g20", "정상회담", "asean 정상", "고위급", "summit"],
    "has_it_inhouse_experience": [
        "it 통역",
        "it 부서",
        "in-house it",
        "테크",
        "기술 기업",
        "aws",
        "네이버",
        "쿠팡",
        "google",
        "microsoft",
    ],
}

INDUSTRY_TOKEN_KEYS = {industry: key for key, industry in PJT_COLUMN_MAPPING.items()}

CLIENT_KEY = "client:"
PERIOD_KEY = "pjt_period:"
TOKEN_PATTERN = re.compile(r"[가-힣A-Za-z0-9+/]+")


def _require_columns(df: pd.DataFrame, columns: Iterable[str]) -> None:
    missing = [col for col in columns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")


def _split_entries(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    return [entry.strip() for entry in text.split("|") if entry.strip()]


def _chunk_entries(entries: Sequence[str], chunk_size: int) -> Iterable[list[str]]:
    if chunk_size <= 0:
        chunk_size = 15
    for i in range(0, len(entries), chunk_size):
        yield entries[i : i + chunk_size]


def _deterministic_chunk_id(talent_id: str, industry: str, chunk_index: int, chunk: list[str]) -> str:
    text = "\n".join(chunk)
    raw = f"{talent_id}|{industry}|{chunk_index}|{text}".encode("utf-8")
    return hashlib.md5(raw).hexdigest()


def _normalize_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if pd.isna(value):
        return False
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "y", "yes", "t"}:
            return True
        if normalized in {"false", "0", "n", "no", "f", ""}:
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return False


def _has_certificate(value) -> bool:
    if pd.isna(value):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return bool(value)


def _get_talent_id(row: pd.Series) -> str | None:
    for key in ("Talent_ID", "talent_id"):
        value = row.get(key)
        if value is not None and not pd.isna(value):
            return str(value)
    return None


def build_project_chunks(df: pd.DataFrame, chunk_size: int) -> pd.DataFrame:
    rows: list[dict] = []
    available_columns = {col: industry for col, industry in PJT_COLUMN_MAPPING.items() if col in df.columns}
    for _, row in df.iterrows():
        talent_id = _get_talent_id(row)
        if talent_id is None:
            continue
        for col, industry in available_columns.items():
            entries = _split_entries(row.get(col, ""))
            if not entries:
                continue
            for chunk_index, chunk in enumerate(_chunk_entries(entries, chunk_size)):
                rows.append(
                    {
                        "talent_id": talent_id,
                        "chunk_id": _deterministic_chunk_id(talent_id, industry, chunk_index, chunk),
                        "industry": industry,
                        "text_chunk": "\n".join(chunk),
                    }
                )
    return pd.DataFrame(rows)


def build_interpreters_meta(df: pd.DataFrame) -> pd.DataFrame:
    meta: list[dict] = []
    available_columns = {col: industry for col, industry in PJT_COLUMN_MAPPING.items() if col in df.columns}
    for _, row in df.iterrows():
        talent_id = _get_talent_id(row)
        if talent_id is None:
            continue
        industries = [industry for col, industry in available_columns.items() if isinstance(row.get(col), str) and row.get(col).strip()]
        meta.append(
            {
                "talent_id": talent_id,
                "name": row.get("name") or row.get("Name"),
                "primary_specializations": ",".join(sorted(set(industries))) if industries else "",
                "has_certificate": _has_certificate(row.get("Has_Certificate")),
                "has_lecture_exp": _normalize_bool(row.get("Has_Lecture_Exp")),
                "average_client_rating": row.get("Client_Feedback_Rating"),
                "average_comlab_rating": row.get("Comlab_Feedback_Rating"),
                "client_feedback_text": row.get("Client_Feedback_Text"),
                "comlab_feedback_text": row.get("Comlab_Feedback_Text"),
                "work_experience_years": row.get("work_experience_years"),
                "work_experience": row.get("work_experience"),
                "certifications": row.get("certifications"),
                "other_details": row.get("other_details"),
            }
        )
    return pd.DataFrame(meta)


def collect_unique_clients(text: str) -> list[str]:
    if not isinstance(text, str):
        return []
    clients: list[str] = []
    for entry in [line.strip() for line in text.split("\n") if line.strip()]:
        lower = entry.lower()
        idx = lower.find(CLIENT_KEY)
        if idx < 0:
            continue
        start = idx + len(CLIENT_KEY)
        period_idx = lower.find(PERIOD_KEY, start)
        end = period_idx if period_idx >= 0 else len(entry)
        segment = entry[start:end].strip().strip(",")
        if not segment:
            continue
        parts = [part.strip() for part in segment.replace("/", ",").split(",") if part.strip()]
        clients.extend(parts or [segment])
    return sorted(set(clients))


def update_chunks_with_metadata(chunks: pd.DataFrame) -> pd.DataFrame:
    if chunks.empty:
        return chunks
    chunks = chunks.copy()
    chunks["unique_clients"] = chunks["text_chunk"].apply(lambda text: "; ".join(collect_unique_clients(text)))
    return chunks


def build_industry_summary(chunks: pd.DataFrame) -> dict[str, list[dict[str, int | str]]]:
    summary: dict[str, list[dict[str, int | str]]] = {}
    if chunks.empty:
        return summary
    for (talent_id, industry), group in chunks.groupby(["talent_id", "industry"]):
        project_count = 0
        for text in group["text_chunk"]:
            project_count += len([line for line in str(text).split("\n") if line.strip()])
        summary.setdefault(str(talent_id), []).append({"industry": industry, "project_count": int(project_count)})
    for values in summary.values():
        values.sort(key=lambda item: (-item["project_count"], item["industry"]))
    return summary


def apply_specialty_flags(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    df = df.copy()
    text_columns = [col for col in ("certifications", "work_experience", "other_details") if col in df.columns]
    for flag_column, keywords in SPECIALTY_KEYWORDS.items():
        lower_keywords = [keyword.lower() for keyword in keywords]

        def _flag(row: pd.Series) -> bool:
            haystack = " ".join(str(row.get(col, "")) for col in text_columns).lower()
            return any(keyword in haystack for keyword in lower_keywords)

        df[flag_column] = df.apply(_flag, axis=1)
    return df


@dataclass
class ChunkingResult:
    chunk_path: Path
    interpreters_path: Path
    chunks: pd.DataFrame
    interpreters: pd.DataFrame
    industry_summary: dict[str, list[dict]]


def run_chunking_stage(source_csv: Path, chunk_csv: Path, interpreters_csv: Path, chunk_size: int) -> ChunkingResult:
    df = pd.read_csv(source_csv)
    _require_columns(df, ["Talent_ID"])
    project_chunks = build_project_chunks(df, chunk_size=chunk_size)
    project_chunks = update_chunks_with_metadata(project_chunks)
    interpreters = build_interpreters_meta(df)
    summary_map = build_industry_summary(project_chunks)
    interpreters["industry_client_summary"] = interpreters["talent_id"].map(
        lambda tid: json.dumps(summary_map.get(str(tid), []), ensure_ascii=False)
    )
    interpreters = apply_specialty_flags(interpreters)
    chunk_csv.parent.mkdir(parents=True, exist_ok=True)
    interpreters_csv.parent.mkdir(parents=True, exist_ok=True)
    project_chunks.to_csv(chunk_csv, index=False)
    interpreters.to_csv(interpreters_csv, index=False)
    return ChunkingResult(chunk_csv, interpreters_csv, project_chunks, interpreters, summary_map)


def build_industry_project_medians(summary_map: dict[str, list[dict]], output_path: Path) -> dict[str, float]:
    """Compute per-industry project count medians for downstream scoring."""
    counts: dict[str, list[int]] = defaultdict(list)
    for entries in summary_map.values():
        for entry in entries:
            industry = entry.get("industry")
            project_count = entry.get("project_count")
            if not isinstance(industry, str):
                continue
            try:
                count_val = int(project_count)
            except (TypeError, ValueError):
                continue
            counts[industry].append(count_val)

    medians: dict[str, float] = {}
    for industry, values in counts.items():
        if not values:
            continue
        sorted_vals = sorted(values)
        mid = len(sorted_vals) // 2
        if len(sorted_vals) % 2 == 0:
            median = (sorted_vals[mid - 1] + sorted_vals[mid]) / 2
        else:
            median = float(sorted_vals[mid])
        medians[industry] = median if median > 0 else 5.0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(medians, ensure_ascii=False, indent=2), encoding="utf-8")
    return medians


def _split_specializations(value: object) -> list[str]:
    if pd.isna(value):
        return []
    if not isinstance(value, str):
        value = str(value)
    return [part.strip() for part in value.split(",") if part.strip()]


def _parse_industry_summary(value: object) -> list[dict]:
    if isinstance(value, list):
        return value
    if pd.isna(value):
        return []
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return []
        if isinstance(parsed, list):
            return parsed
    return []


def _to_float(value: object) -> float | None:
    if pd.isna(value):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if not (numeric == numeric):  # NaN check
        return None
    return numeric


def build_interpreters_json(interpreters: pd.DataFrame, chunks: pd.DataFrame, output_path: Path) -> list[dict]:
    """Serialize interpreter metadata and chunks to interpreters.json."""
    chunk_map: dict[str, list[str]] = defaultdict(list)
    if not chunks.empty:
        for _, row in chunks.iterrows():
            talent_id = str(row.get("talent_id", "")).strip()
            text = str(row.get("text_chunk", "")).strip()
            if not talent_id or not text:
                continue
            chunk_map[talent_id].append(text)

    records: list[dict] = []
    if interpreters.empty:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("[]", encoding="utf-8")
        return records

    for _, row in interpreters.iterrows():
        talent_id = str(row.get("talent_id", "")).strip()
        name = str(row.get("name", "")).strip()
        if not talent_id or not name:
            continue

        specialization_tags = _split_specializations(row.get("primary_specializations", ""))
        chunk_texts = chunk_map.get(talent_id, [])
        profile_text = "\n\n".join(chunk_texts)
        tokens = Counter(TOKEN_PATTERN.findall(profile_text.lower()))
        industry_token_map: dict[str, float] = {}
        industry_columns: set[str] = set()
        for industry_label, column_key in INDUSTRY_TOKEN_KEYS.items():
            keyword = industry_label.split("/")[0].lower()
            score = float(tokens.get(keyword, 0))
            industry_token_map[column_key] = score
            if score > 0:
                industry_columns.add(industry_label)
        industry_columns.update(specialization_tags)

        industry_summary = _parse_industry_summary(row.get("industry_client_summary", []))
        flags = {
            "hasMedicalExpertise": _normalize_bool(row.get("has_medical_expertise")),
            "hasLegalExperience": _normalize_bool(row.get("has_legal_experience")),
            "hasSemiconductorExperience": _normalize_bool(row.get("has_semiconductor_experience")),
            "hasDefenseExperience": _normalize_bool(row.get("has_defense_experience")),
            "hasTopTierDiplomacy": _normalize_bool(row.get("has_top_tier_diplomacy")),
            "hasItInhouseExperience": _normalize_bool(row.get("has_it_inhouse_experience")),
        }

        record = {
            "talentId": talent_id,
            "name": name,
            "profileText": profile_text,
            "specializationTags": specialization_tags,
            "industryTokenMap": industry_token_map,
            "industryColumns": sorted(industry_columns),
            "education": "",
            "workExperience": row.get("work_experience", ""),
            "certifications": row.get("certifications", ""),
            "otherDetails": row.get("other_details", ""),
            "projectContext": profile_text,
            "clientFeedbackText": row.get("client_feedback_text", ""),
            "clientFeedbackRating": row.get("average_client_rating", ""),
            "comlabFeedbackText": row.get("comlab_feedback_text", ""),
            "comlabFeedbackRating": row.get("average_comlab_rating", ""),
            "workExperienceYears": _to_float(row.get("work_experience_years")),
            "industryClientSummary": industry_summary,
            "workExperienceSummary": row.get("work_experience", ""),
            "certificationSummary": row.get("certifications", ""),
            "otherDetailsSummary": row.get("other_details", ""),
            "flags": flags,
        }
        records.append(record)

    records.sort(key=lambda item: item["talentId"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return records


class OllamaEmbeddings(Embeddings):
    """LangChain-compatible embedding wrapper for Ollama REST API."""

    def __init__(self, model: str, host: str, timeout: float = 60.0, max_retries: int = 3) -> None:
        self.model = model
        self.url = f"{host.rstrip('/')}/api/embeddings"
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()

    def _embed(self, text: str) -> list[float]:
        payload = {"model": self.model, "prompt": text}
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.post(self.url, json=payload, timeout=self.timeout)
                response.raise_for_status()
                data = response.json()
                return data["embedding"]
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                time.sleep(min(2**attempt, 10))
        raise RuntimeError(f"Failed to fetch embedding after {self.max_retries} attempts") from last_error

    def embed_documents(self, texts: List[str]) -> List[List[float]]:  # type: ignore[override]
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> List[float]:  # type: ignore[override]
        return self._embed(text)


def load_documents(chunk_csv: Path) -> list[Document]:
    df = pd.read_csv(chunk_csv).fillna("")
    documents: list[Document] = []
    for _, row in df.iterrows():
        content = str(row.get("text_chunk", "")).strip()
        if not content:
            continue
        clients = str(row.get("unique_clients", "")).strip()
        if clients:
            content = f"{content}\nClients: {clients}"
        metadata = {
            "chunk_id": row.get("chunk_id"),
            "talent_id": row.get("talent_id"),
            "industry": row.get("industry"),
        }
        documents.append(Document(page_content=content, metadata=metadata))
    return documents


def run_embedding_stage(
    chunk_csv: Path,
    faiss_dir: Path,
    model: str,
    host: str,
    timeout: float,
    max_retries: int,
) -> dict:
    documents = load_documents(chunk_csv)
    if not documents:
        raise ValueError("No documents found for embedding")
    embeddings = OllamaEmbeddings(model=model, host=host, timeout=timeout, max_retries=max_retries)
    vectorstore = FAISS.from_documents(documents, embeddings)
    faiss_dir.mkdir(parents=True, exist_ok=True)
    vectorstore.save_local(str(faiss_dir))
    manifest = {
        "model": model,
        "host": host,
        "chunk_file": str(chunk_csv),
        "num_chunks": len(documents),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (faiss_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Interpreter chunk + embedding pipeline")
    parser.add_argument("--source-csv", default="translator_19_resume_eval_merged.csv")
    parser.add_argument("--chunk-output", default="interpreter_chunks.csv")
    parser.add_argument("--interpreters-output", default="interpreters.csv")
    parser.add_argument("--industry-median-json", default="industry_project_medians.json")
    parser.add_argument("--interpreters-json", default="interpreters.json")
    parser.add_argument("--chunk-size", type=int, default=30)
    parser.add_argument("--skip-embeddings", action="store_true")
    parser.add_argument("--faiss-dir", default="faiss_ollama_index")
    parser.add_argument("--ollama-host", default="http://54.80.195.41:11434")
    parser.add_argument("--ollama-model", default="bge-m3")
    parser.add_argument("--ollama-timeout", type=float, default=60.0)
    parser.add_argument("--ollama-max-retries", type=int, default=3)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    source_csv = Path(args.source_csv)
    chunk_csv = Path(args.chunk_output)
    interpreters_csv = Path(args.interpreters_output)
    median_json = Path(args.industry_median_json)
    interpreters_json = Path(args.interpreters_json)
    faiss_dir = Path(args.faiss_dir)

    print(f"Loading source CSV: {source_csv}")
    chunk_result = run_chunking_stage(source_csv, chunk_csv, interpreters_csv, chunk_size=args.chunk_size)
    print(f"Wrote {len(chunk_result.chunks)} chunks to {chunk_result.chunk_path}")
    print(f"Wrote {len(chunk_result.interpreters)} interpreters to {chunk_result.interpreters_path}")
    build_industry_project_medians(chunk_result.industry_summary, median_json)
    print(f"Wrote industry project medians -> {median_json}")
    build_interpreters_json(chunk_result.interpreters, chunk_result.chunks, interpreters_json)
    print(f"Wrote interpreter profiles JSON -> {interpreters_json}")

    if args.skip_embeddings:
        print("Skipping embedding stage per flag.")
        return

    print("Running embedding stage via Ollama ...")
    manifest = run_embedding_stage(
        chunk_csv=chunk_csv,
        faiss_dir=faiss_dir,
        model=args.ollama_model,
        host=args.ollama_host,
        timeout=args.ollama_timeout,
        max_retries=args.ollama_max_retries,
    )
    print(f"Embedding manifest written to {faiss_dir / 'manifest.json'}")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
