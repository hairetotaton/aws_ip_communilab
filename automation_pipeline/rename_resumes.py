#!/usr/bin/env python3
"""Rename resume PDFs based on first-page Hangul names."""

from __future__ import annotations

import argparse
from datetime import datetime
import re
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

import pandas as pd
from PyPDF2 import PdfReader

PATTERN = re.compile(r"^[A-Z0-9-]+_[A-Z]{2,4}_\d{4}_v\d+\.pdf$", re.IGNORECASE)
HANGUL_START = ord("\uAC00")
HANGUL_END = ord("\uD7A3")
SURNAME_MAP = {
    "김": "K",
    "이": "L",
    "박": "P",
    "최": "C",
    "정": "J",
    "조": "C",
    "장": "J",
    "한": "H",
    "임": "L",
    "윤": "Y",
    "유": "Y",
    "양": "Y",
    "오": "O",
    "권": "K",
    "강": "K",
    "고": "K",
    "구": "K",
    "나": "N",
    "노": "R",
    "문": "M",
    "배": "B",
    "서": "S",
    "송": "S",
    "손": "S",
    "안": "A",
    "원": "W",
    "우": "W",
    "차": "C",
    "하": "H",
    "홍": "H",
    "황": "H",
}
CHO_MAP = {
    0: "K",
    1: "K",
    2: "N",
    3: "D",
    4: "T",
    5: "R",
    6: "M",
    7: "B",
    8: "P",
    9: "S",
    10: "S",
    11: "L",
    12: "J",
    13: "J",
    14: "C",
    15: "K",
    16: "T",
    17: "P",
    18: "H",
}


def is_hangul_char(ch: str) -> bool:
    return HANGUL_START <= ord(ch) <= HANGUL_END


def normalize_hangul(text: str) -> str:
    return "".join(ch for ch in text if is_hangul_char(ch))


def extract_candidate(text: str) -> str | None:
    lines = text.splitlines()
    for line in lines:
        compact = "".join(line.split())
        if not compact:
            continue
        # Skip headers such as "이력서", "Resume" etc.
        if compact.startswith(("이력서", "RESUME", "Resume", "CURRICULUMVITAE")):
            continue
        for key in ("성명", "이름"):
            if key in compact:
                suffix = compact.split(key, 1)[1].lstrip(":")
                match = re.search(r"[가-힣]{2,4}", suffix)
                if match:
                    result = normalize_hangul(match.group(0))
                    if len(result) > 3:
                        result = result[:3]
                    if len(result) >= 2:
                        return result
        match = re.search(r"[가-힣]{2,4}", compact)
        if match:
            candidate = normalize_hangul(match.group(0))
            if len(candidate) > 3:
                candidate = candidate[:3]
            if len(candidate) >= 2 and candidate != "이력서":
                return candidate
    return None


def name_to_initials(name: str) -> str:
    if not name:
        return "INT"
    initials: List[str] = []
    for idx, ch in enumerate(name):
        if not is_hangul_char(ch):
            continue
        if idx == 0 and ch in SURNAME_MAP:
            initials.append(SURNAME_MAP[ch])
            continue
        code = ord(ch) - HANGUL_START
        cho = code // 588
        initials.append(CHO_MAP.get(cho, "X"))
    return "".join(initials) or "INT"


def sanitize(token: str) -> str:
    token = re.sub(r"[^A-Za-z0-9-]", "-", token.strip())
    token = re.sub(r"-{2,}", "-", token).strip("-")
    return token or "ID"


def build_prefix(name: str, mapping: Dict[str, str], initials: str, fallback_prefix: str) -> str:
    talent_id = mapping.get(name)
    if talent_id:
        return sanitize(talent_id)
    return sanitize(f"{fallback_prefix}-{initials}")


def rename_file(
    path: Path,
    year: int,
    dry_run: bool,
    mapping: Dict[str, str],
    fallback_prefix: str,
    force: bool,
) -> Tuple[str, str] | None:
    if PATTERN.match(path.name) and not force:
        return None
    with path.open("rb") as handle:
        reader = PdfReader(handle)
        if not reader.pages:
            raise ValueError(f"{path} has no pages")
        text = reader.pages[0].extract_text() or ""
    candidate = extract_candidate(text)
    if not candidate:
        raise ValueError(f"No Hangul name found in {path}")
    initials = name_to_initials(candidate)
    prefix = build_prefix(candidate, mapping, initials, fallback_prefix)
    version = 1
    while True:
        new_name = f"{prefix}_{initials}_{year}_v{version}.pdf"
        target = path.with_name(new_name)
        if not target.exists():
            break
        version += 1
    if not dry_run:
        path.rename(target)
    return path.name, target.name


def load_mappings(specs: Sequence[str]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for spec in specs:
        parts = spec.split(":")
        if len(parts) not in (3, 4):
            raise ValueError(
                f"Mapping spec must be 'path:name_col:id_col[:skiprows]', got: {spec}"
            )
        path, name_col, id_col = parts[:3]
        skiprows = int(parts[3]) if len(parts) == 4 else None
        read_kwargs = {"skiprows": skiprows} if skiprows else {}
        df = pd.read_csv(path, **read_kwargs)
        for _, row in df.iterrows():
            name = str(row.get(name_col, "")).strip()
            talent_id = row.get(id_col)
            if not name or pd.isna(talent_id):
                continue
            mapping[name] = str(talent_id).strip()
    return mapping


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rename resume PDFs using Hangul names + Talent IDs")
    parser.add_argument("--dirs", nargs="+", default=["resume"], help="Directories containing PDFs")
    parser.add_argument("--year", type=int, default=datetime.now().year, help="Year tag for filenames")
    parser.add_argument("--dry-run", action="store_true", help="Show planned renames without applying them")
    parser.add_argument(
        "--mapping",
        action="append",
        default=[],
        help="Mapping spec in the form 'path:name_col:id_col'. Can be repeated.",
    )
    parser.add_argument(
        "--fallback-prefix",
        default="TMP",
        help="Prefix used when no Talent ID mapping is found (default: TMP).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rename files even if they already match the naming pattern.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    mapping = load_mappings(args.mapping) if args.mapping else {}
    results: Dict[str, str] = {}
    for directory in args.dirs:
        dir_path = Path(directory)
        if not dir_path.exists():
            continue
        for pdf_path in sorted(dir_path.glob("*.pdf")):
            try:
                outcome = rename_file(
                    pdf_path,
                    args.year,
                    args.dry_run,
                    mapping,
                    args.fallback_prefix,
                    args.force,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"[WARN] {pdf_path}: {exc}")
                continue
            if outcome:
                old_name, new_name = outcome
                results[str(pdf_path.parent / old_name)] = new_name
                print(f"Renamed {pdf_path.parent / old_name} -> {pdf_path.parent / new_name}")
    if not results:
        print("No files renamed.")


if __name__ == "__main__":
    main()
