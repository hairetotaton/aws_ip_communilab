#!/usr/bin/env python3
"""Enrich interpreters.csv with interpretation types and language pairs."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
INTERPRETERS_PATH = BASE_DIR / 'interpreters.csv'
CHUNKS_PATH = BASE_DIR / 'interpreter_chunks.csv'
OUTPUT_PATH = BASE_DIR / 'interpreters_enriched.csv'


LANGUAGE_PATTERNS = [
    (re.compile(r'(한-영|영-한|Korean-English|English-Korean)', re.I), '한-영'),
    (re.compile(r'(한-중|중-한|Korean-Chinese|Chinese-Korean)', re.I), '한-중'),
    (re.compile(r'(한-일|일-한|Korean-Japanese|Japanese-Korean)', re.I), '한-일'),
    (re.compile(r'(한-독|독-한|Korean-German|German-Korean)', re.I), '한-독'),
    (re.compile(r'(한-프|프-한|Korean-French|French-Korean)', re.I), '한-프'),
    (re.compile(r'(한-스|스-한|Korean-Spanish|Spanish-Korean)', re.I), '한-스'),
    (re.compile(r'(한-러|러-한|Korean-Russian|Russian-Korean)', re.I), '한-러'),
    (re.compile(r'(한-베|베-한|Korean-Vietnamese|Vietnamese-Korean)', re.I), '한-베'),
    (re.compile(r'(한-포|포-한|Korean-Portuguese|Portuguese-Korean)', re.I), '한-포'),
    (re.compile(r'(한-이|이-한|Korean-Italian|Italian-Korean)', re.I), '한-이'),
    (re.compile(r'(한-아|아-한|Korean-Arabic|Arabic-Korean)', re.I), '한-아'),
]

DEFAULT_LANGUAGE = '한-영'
DEFAULT_INTERPRETATION_TYPES = ['동시통역', '순차통역', '위스퍼링']


def collect_language_pairs(chunks_path: Path) -> dict[str, set[str]]:
    language_map: dict[str, set[str]] = defaultdict(set)
    with chunks_path.open(encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            text = row.get('text_chunk', '')
            talent_id = row.get('talent_id')
            if not talent_id or not text:
                continue
            for pattern, label in LANGUAGE_PATTERNS:
                if pattern.search(text):
                    language_map[talent_id].add(label)
    return language_map


def enrich_interpreters() -> None:
    language_map = collect_language_pairs(CHUNKS_PATH)

    with INTERPRETERS_PATH.open(encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        extra_fields = ['interpretation_types', 'language_pairs']
        output_fieldnames = fieldnames + [field for field in extra_fields if field not in fieldnames]

        rows = []
        for row in reader:
            talent_id = row.get('talent_id', '').strip()
            if not talent_id:
                rows.append(row)
                continue

            languages = sorted(language_map.get(talent_id, set()))
            if not languages:
                languages = [DEFAULT_LANGUAGE]

            row['interpretation_types'] = json.dumps(DEFAULT_INTERPRETATION_TYPES, ensure_ascii=False)
            row['language_pairs'] = json.dumps(languages, ensure_ascii=False)
            rows.append(row)

    with OUTPUT_PATH.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f'Wrote enriched interpreter metadata to {OUTPUT_PATH}')


if __name__ == '__main__':
    enrich_interpreters()
