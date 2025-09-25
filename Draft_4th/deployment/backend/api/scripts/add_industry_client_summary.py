#!/usr/bin/env python3
"""Build per-industry client summaries and append them to interpreters.csv."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd


ROOT = Path(__file__).resolve().parents[3]
CHUNKS_PATH = ROOT / "backend" / "api" / "data" / "interpreter_chunks.csv"
INTERPRETERS_PATH = ROOT / "backend" / "api" / "data" / "interpreters.csv"


CLIENT_KEY = "client:"
CONTENT_KEY = "pjt_content:"
PERIOD_KEY = "pjt_period:"


def _split_entries(text: str) -> Iterable[str]:
    for entry in text.split("|"):
        cleaned = entry.strip()
        if cleaned:
            yield cleaned


def _extract_client_segment(entry: str) -> str:
    lower = entry.lower()
    client_index = lower.find(CLIENT_KEY)
    if client_index < 0:
        return ""
    start = client_index + len(CLIENT_KEY)
    content_index = lower.find(CONTENT_KEY, start)
    period_index = lower.find(PERIOD_KEY, start)

    end_candidates = [idx for idx in (content_index, period_index) if idx >= 0]
    end = min(end_candidates) if end_candidates else len(entry)
    segment = entry[start:end].strip().strip(",")
    return segment


def _split_client_names(segment: str) -> List[str]:
    if not segment:
        return []
    raw_parts = re.split(r"[,/]|(?:\s+[&와및]\s+)", segment)
    clients: List[str] = []
    for part in raw_parts:
        name = part.strip()
        if name:
            clients.append(name)
    return clients or [segment.strip()]


def _extract_period(entry: str) -> Optional[str]:
    lower = entry.lower()
    period_index = lower.find(PERIOD_KEY)
    if period_index < 0:
        return None
    start = period_index + len(PERIOD_KEY)
    remainder = entry[start:].strip()
    return remainder.split("|")[0].strip()


def _period_key(period: Optional[str]) -> Tuple[int, int]:
    if not period:
        return (0, 0)
    period = period.strip()
    if not period:
        return (0, 0)
    if "현재" in period:
        return (9999, 99)
    match = re.search(r"(\d{4})(?:[.\-/](\d{1,2}))?", period)
    if not match:
        return (0, 0)
    year = int(match.group(1))
    month = int(match.group(2)) if match.group(2) else 12
    return (year, month)


def build_industry_client_summary(chunks: pd.DataFrame) -> Dict[str, List[Dict[str, object]]]:
    summary: Dict[str, Dict[str, Dict[str, object]]] = defaultdict(lambda: defaultdict(lambda: {
        "industry": "",
        "project_count": 0,
        "unique_clients": set(),
        "latest_period": None,
        "_latest_key": (0, 0),
    }))

    industry_rows = chunks[chunks["source_type"] == "INDUSTRY_EXP"]
    for _, row in industry_rows.iterrows():
        talent_id = row.get("talent_id")
        industry = row.get("source_context")
        text = row.get("text_chunk")
        if not isinstance(talent_id, str) or not isinstance(industry, str) or not isinstance(text, str):
            continue

        entry_store = summary[talent_id][industry]
        entry_store["industry"] = industry

        for entry in _split_entries(text):
            clients_segment = _extract_client_segment(entry)
            client_names = _split_client_names(clients_segment)
            period = _extract_period(entry)

            entry_store["project_count"] += 1
            entry_store["unique_clients"].update(client_names)

            key = _period_key(period)
            if key > entry_store.get("_latest_key", (0, 0)):
                entry_store["_latest_key"] = key
                entry_store["latest_period"] = period

    condensed: Dict[str, List[Dict[str, object]]] = {}
    for talent_id, industries in summary.items():
        items: List[Dict[str, object]] = []
        for industry_values in industries.values():
            clients_sorted = sorted(industry_values["unique_clients"])
            items.append({
                "industry": industry_values["industry"],
                "project_count": int(industry_values["project_count"]),
                "unique_clients": clients_sorted,
                "latest_period": industry_values.get("latest_period"),
            })
        items.sort(key=lambda item: (-item["project_count"], item["industry"]))
        condensed[talent_id] = items
    return condensed


def main() -> None:
    if not CHUNKS_PATH.exists() or not INTERPRETERS_PATH.exists():
        raise FileNotFoundError("Required CSV files were not found in backend/api/data")

    chunks_df = pd.read_csv(CHUNKS_PATH)
    summary_map = build_industry_client_summary(chunks_df)

    interpreters_df = pd.read_csv(INTERPRETERS_PATH)
    interpreters_df["industry_client_summary"] = interpreters_df["talent_id"].map(
        lambda tid: json.dumps(summary_map.get(tid, []), ensure_ascii=False)
    )

    interpreters_df.to_csv(INTERPRETERS_PATH, index=False)
    print(f"Updated interpreters.csv with industry_client_summary for {len(summary_map)} talents.")


if __name__ == "__main__":
    main()
