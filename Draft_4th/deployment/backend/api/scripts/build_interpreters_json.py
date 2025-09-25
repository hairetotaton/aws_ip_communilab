#!/usr/bin/env python3
"""Generate interpreters.json from interpreters.csv and interpreter_chunks.csv."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List


ROOT = Path(__file__).resolve().parents[4]

CSV_META_PATH = ROOT / 'deployment' / 'interpreter_chunks.csv'
CSV_SUMMARY_PATH = ROOT / 'deployment' / 'interpreters.csv'
OUTPUT_PATH = ROOT / 'deployment' / 'backend' / 'api' / 'data' / 'interpreters.json'

INDUSTRY_KEYS = {
    'IT/기술/통신': 'pjt_it',
    '노동/노무/인사/HR': 'pjt_hr',
    '법률/규제/행정': 'pjt_law',
    '조선/해양/물류': 'pjt_ship',
    '금융/경제/보험/회계/세무': 'pjt_finance',
    'IPO/IR/투자자관계/증권상장': 'pjt_ipo',
    '에너지/자원/환경/기후': 'pjt_energy',
    '반도체/디스플레이/전자': 'pjt_semicon',
    '블록체인/가상자산/핀테크': 'pjt_blockchain',
    '의료/제약/보건/바이오': 'pjt_medical',
    '식품/농업/F&B': 'pjt_food',
    '소비재/유통/리테일/마케팅': 'pjt_consumer',
    '건설/건축/인프라': 'pjt_construction',
    '국방/안보/방위산업/무기': 'pjt_defense',
    '자동차/모빌리티/항공우주': 'pjt_auto',
    '외교/정치/국제관계/북한': 'pjt_politics',
    '배터리/전기화학/소재': 'pjt_battery',
    '문화/엔터/미디어/스포츠': 'pjt_culture',
}


@dataclass
class Interpreter:
    talent_id: str
    name: str = ''
    specialization_tags: List[str] = field(default_factory=list)
    has_certificate: bool = False
    has_lecture_exp: bool = False
    average_client_rating: str = ''
    average_comlab_rating: str = ''
    work_experience_years: float | None = None
    industry_client_summary: List[Dict[str, object]] = field(default_factory=list)
    work_experience_text: str = ''
    certifications_text: str = ''
    other_details_text: str = ''
    has_medical_expertise: bool = False
    has_legal_experience: bool = False
    has_semiconductor_experience: bool = False
    has_defense_experience: bool = False
    has_top_tier_diplomacy: bool = False
    has_it_inhouse_experience: bool = False
    chunks: Dict[str, List[str]] = field(default_factory=lambda: defaultdict(list))

    def add_chunk(self, source_type: str, text: str) -> None:
        if source_type:
            self.chunks[source_type].append(text.strip())

    def to_json_record(self) -> Dict[str, object]:
        profile_text = '\n\n'.join(
            '\n'.join(texts)
            for _, texts in sorted(self.chunks.items())
            if texts
        )
        industry_token_map, industry_columns = build_industry_stats(
            profile_text,
            self.specialization_tags,
        )
        return {
            'talentId': self.talent_id,
            'name': self.name,
            'profileText': profile_text,
            'specializationTags': self.specialization_tags,
            'industryTokenMap': industry_token_map,
            'industryColumns': industry_columns,
            'education': '\n\n'.join(self.chunks.get('EDUCATION', [])),
            'workExperience': '\n\n'.join(self.chunks.get('WORK_HISTORY', [])),
            'certifications': '\n\n'.join(self.chunks.get('CERTIFICATION', [])),
            'otherDetails': '\n\n'.join(self.chunks.get('OTHER_DETAILS', [])),
            'projectContext': '\n\n'.join(self.chunks.get('PROJECT', [])),
            'clientFeedbackText': '\n\n'.join(self.chunks.get('CLIENT_FEEDBACK', [])),
            'clientFeedbackRating': self.average_client_rating,
            'comlabFeedbackText': '\n\n'.join(self.chunks.get('COMLAB_FEEDBACK', [])),
            'comlabFeedbackRating': self.average_comlab_rating,
            'workExperienceYears': self.work_experience_years,
            'industryClientSummary': self.industry_client_summary,
            'workExperienceSummary': self.work_experience_text,
            'certificationSummary': self.certifications_text,
            'otherDetailsSummary': self.other_details_text,
            'flags': {
                'hasMedicalExpertise': self.has_medical_expertise,
                'hasLegalExperience': self.has_legal_experience,
                'hasSemiconductorExperience': self.has_semiconductor_experience,
                'hasDefenseExperience': self.has_defense_experience,
                'hasTopTierDiplomacy': self.has_top_tier_diplomacy,
                'hasItInhouseExperience': self.has_it_inhouse_experience,
            }
        }


def build_industry_stats(profile_text: str, tags: Iterable[str]) -> tuple[Dict[str, float], List[str]]:
    tokens = Counter(re.findall(r'[가-힣A-Za-z0-9+/]+', profile_text.lower()))
    token_map = {}
    columns = []
    for label, key in INDUSTRY_KEYS.items():
        keyword = label.split('/')[0].lower()
        score = float(tokens.get(keyword, 0))
        token_map[key] = score
        if score > 0:
            columns.append(label)
    for tag in tags:
        columns.append(tag)
    return token_map, sorted(set(columns))


def load_summary_csv() -> Dict[str, Interpreter]:
    interpreters: Dict[str, Interpreter] = {}
    with CSV_SUMMARY_PATH.open(encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            talent_id = row['talent_id']
            if not talent_id:
                continue
            interpreter = interpreters.setdefault(talent_id, Interpreter(talent_id=talent_id))
            interpreter.name = row.get('name', '').strip()
            interpreter.average_client_rating = str(row.get('average_client_rating', '')).strip()
            interpreter.average_comlab_rating = str(row.get('average_comlab_rating', '')).strip()
            interpreter.has_certificate = str(row.get('has_certificate', '')).strip().lower() == 'true'
            interpreter.has_lecture_exp = str(row.get('has_lecture_exp', '')).strip().lower() == 'true'

            years = row.get('work_experience_years')
            try:
                interpreter.work_experience_years = float(years) if years == years else None  # NaN check
            except (TypeError, ValueError):
                interpreter.work_experience_years = None

            summary_raw = row.get('industry_client_summary', '')
            if isinstance(summary_raw, str) and summary_raw.strip():
                try:
                    interpreter.industry_client_summary = json.loads(summary_raw)
                except json.JSONDecodeError:
                    interpreter.industry_client_summary = []

            interpreter.work_experience_text = str(row.get('work_experience', '')).strip()
            interpreter.certifications_text = str(row.get('certifications', '')).strip()
            interpreter.other_details_text = str(row.get('other_details', '')).strip()

            interpreter.has_medical_expertise = str(row.get('has_medical_expertise', '')).strip().lower() == 'true'
            interpreter.has_legal_experience = str(row.get('has_legal_experience', '')).strip().lower() == 'true'
            interpreter.has_semiconductor_experience = str(row.get('has_semiconductor_experience', '')).strip().lower() == 'true'
            interpreter.has_defense_experience = str(row.get('has_defense_experience', '')).strip().lower() == 'true'
            interpreter.has_top_tier_diplomacy = str(row.get('has_top_tier_diplomacy', '')).strip().lower() == 'true'
            interpreter.has_it_inhouse_experience = str(row.get('has_it_inhouse_experience', '')).strip().lower() == 'true'
            specializations = row.get('primary_specializations', '')
            if specializations:
                interpreter.specialization_tags = [tag.strip() for tag in specializations.split(',') if tag.strip()]
    return interpreters


def load_chunks(interpreters: Dict[str, Interpreter]) -> None:
    with CSV_META_PATH.open(encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            talent_id = row.get('talent_id')
            text = row.get('text_chunk', '').strip()
            source_type = row.get('source_type', '').upper() or 'INDUSTRY_EXP'
            if source_type == 'INDUSTRY_EXP' and not row.get('source_type'):
                source_type = 'INDUSTRY_EXP'
            if not talent_id or not text:
                continue
            interpreter = interpreters.setdefault(talent_id, Interpreter(talent_id=talent_id))
            interpreter.add_chunk(source_type, text)


def main() -> None:
    interpreters = load_summary_csv()
    load_chunks(interpreters)

    records = [interpreter.to_json_record() for interpreter in interpreters.values() if interpreter.name]
    records.sort(key=lambda item: item['talentId'])

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open('w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f'Wrote {len(records)} interpreters to {OUTPUT_PATH}')


if __name__ == '__main__':
    main()
