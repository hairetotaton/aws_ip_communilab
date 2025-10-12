#!/usr/bin/env python3
"""Generate DOCX recommendation report from template."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, Any

from docx import Document


def _normalize(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _replace_in_paragraph(paragraph, mapping: Dict[str, str]) -> None:
    for key, value in mapping.items():
        if key in paragraph.text:
            for run in paragraph.runs:
                if key in run.text:
                    run.text = run.text.replace(key, value)


def _replace_in_table(table, mapping: Dict[str, str]) -> None:
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                _replace_in_paragraph(paragraph, mapping)
            for inner_table in cell.tables:
                _replace_in_table(inner_table, mapping)


def apply_placeholders(document: Document, mapping: Dict[str, str]) -> None:
    for paragraph in document.paragraphs:
        _replace_in_paragraph(paragraph, mapping)
    for table in document.tables:
        _replace_in_table(table, mapping)


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: docx_report_generator.py <template_path> <output_path>", file=sys.stderr)
        sys.exit(1)

    template_path = Path(sys.argv[1]).resolve()
    output_path = Path(sys.argv[2]).resolve()

    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError as exc:
        print(f"Invalid JSON input: {exc}", file=sys.stderr)
        sys.exit(1)

    placeholders = payload.get("placeholders") or {}
    mapping = {key: _normalize(value) for key, value in placeholders.items()}

    if not template_path.exists():
        print(f"Template not found at {template_path}", file=sys.stderr)
        sys.exit(1)

    document = Document(str(template_path))
    apply_placeholders(document, mapping)
    document.save(str(output_path))


if __name__ == "__main__":
    main()
