#!/usr/bin/env python3
"""Convert Word docs to PDFs (via LibreOffice) and report page counts."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict

from PyPDF2 import PdfReader

ROOT = Path(__file__).resolve().parent.parent


def find_libreoffice_bin() -> Path | None:
    env_path = os.environ.get("LIBREOFFICE_BIN")
    if env_path:
        return Path(env_path)

    opt_dir = ROOT / "libreoffice_local" / "opt"
    if opt_dir.exists():
        candidates = sorted(opt_dir.glob("libreoffice*/program/soffice"))
        if candidates:
            return candidates[-1]

    which_path = shutil.which("soffice")
    return Path(which_path) if which_path else None


def convert_word_docs(input_dir: Path, output_dir: Path) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    soffice = find_libreoffice_bin()
    if not soffice:
        raise RuntimeError("LibreOffice (soffice) binary not found. Install it or set LIBREOFFICE_BIN.")

    created: List[Path] = []
    for ext in ("*.doc", "*.docx"):
        for doc_path in sorted(input_dir.glob(ext)):
            cmd = [
                str(soffice),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(output_dir),
                str(doc_path),
            ]
            subprocess.run(cmd, check=True)
            output_pdf = output_dir / f"{doc_path.stem}.pdf"
            print(f"Converted {doc_path} -> {output_pdf}")
            created.append(output_pdf)

    if not created:
        print(f"No Word files (*.docx / *.doc) found in {input_dir}")
    return created


def collect_page_counts(pdf_files: List[Path]) -> List[Dict[str, int]]:
    records: List[Dict[str, int]] = []
    for pdf_path in pdf_files:
        with pdf_path.open("rb") as handle:
            reader = PdfReader(handle)
            count = len(reader.pages)
        records.append({"file_name": pdf_path.name, "page_count": count})
        print(f"{pdf_path}: {count} pages")
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Word docs to PDFs and emit page counts.")
    parser.add_argument("--input-dir", default="word_docs", type=Path, help="Directory containing Word files")
    parser.add_argument("--output-dir", default="pdf_docs", type=Path, help="Directory to place converted PDFs")
    parser.add_argument("--page-count-json", type=Path, default=None, help="Optional path to save page counts JSON")
    args = parser.parse_args()

    pdf_files = convert_word_docs(args.input_dir, args.output_dir)
    if not pdf_files:
        return
    counts = collect_page_counts(pdf_files)
    if args.page_count_json:
        args.page_count_json.parent.mkdir(parents=True, exist_ok=True)
        args.page_count_json.write_text(json.dumps(counts, indent=2), encoding="utf-8")
        print(f"Saved page counts -> {args.page_count_json}")


if __name__ == "__main__":
    main()
