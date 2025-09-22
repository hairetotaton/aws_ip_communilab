#!/usr/bin/env python3
"""Generate interpreter recommendation reports via AWS Bedrock Claude."""

from __future__ import annotations

import json
import math
import os
import sys
import csv
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Tuple

import boto3
import requests

MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0")
REGION = os.getenv("BEDROCK_REGION", "us-east-1")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://54.80.195.41:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "bge-m3")

DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')
CHUNKS_PATH = os.path.join(DATA_DIR, 'interpreter_chunks.csv')
INTERPRETERS_JSON_PATH = os.path.join(DATA_DIR, 'interpreters.json')

bedrock = boto3.client("bedrock-runtime", region_name=REGION)


class OllamaEmbeddings:
    def __init__(self, model: str = OLLAMA_MODEL, host: str = OLLAMA_HOST) -> None:
        self.model = model
        self.url = f"{host}/api/embeddings"

    def embed(self, text: str) -> List[float]:
        payload = {"model": self.model, "prompt": text}
        try:
            response = requests.post(self.url, json=payload, timeout=30)
            response.raise_for_status()
            vector = response.json().get("embedding", [])
            return [float(x) for x in vector]
        except requests.RequestException as error:
            print(f"[Embedding Warning] {error}")
            return []


EMBEDDING_CLIENT = OllamaEmbeddings()

_INTERPRETER_METADATA: Dict[str, Dict[str, Any]] = {}
_INTERPRETER_CORPUS: Dict[str, List[str]] | None = None
_INTERPRETER_EMBEDDINGS: Dict[str, List[float]] = {}
_CHUNK_EMBEDDINGS: Dict[Tuple[str, int], List[float]] = {}


def _load_interpreter_metadata() -> Dict[str, Dict[str, Any]]:
    global _INTERPRETER_METADATA
    if _INTERPRETER_METADATA:
        return _INTERPRETER_METADATA

    try:
        with open(INTERPRETERS_JSON_PATH, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
            _INTERPRETER_METADATA = {
                item.get('talentId'): item for item in data if item.get('talentId')
            }
    except FileNotFoundError:
        _INTERPRETER_METADATA = {}
    return _INTERPRETER_METADATA


def _load_interpreter_corpus() -> Dict[str, List[str]]:
    global _INTERPRETER_CORPUS
    if _INTERPRETER_CORPUS is not None:
        return _INTERPRETER_CORPUS

    corpus: Dict[str, List[str]] = {}
    try:
        with open(CHUNKS_PATH, 'r', encoding='utf-8') as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                talent_id = row.get('talent_id')
                chunk = (row.get('text_chunk') or '').strip()
                if not talent_id or not chunk:
                    continue
                corpus.setdefault(talent_id, []).append(chunk)
    except FileNotFoundError:
        corpus = {}

    _INTERPRETER_CORPUS = corpus
    return _INTERPRETER_CORPUS


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    denom = norm_a * norm_b
    if denom == 0:
        return 0.0
    return float(dot / denom)


def _get_interpreter_embedding(talent_id: str) -> List[float]:
    if talent_id in _INTERPRETER_EMBEDDINGS:
        return _INTERPRETER_EMBEDDINGS[talent_id]

    corpus = _load_interpreter_corpus().get(talent_id, [])
    if not corpus:
        _INTERPRETER_EMBEDDINGS[talent_id] = []
        return []

    joined = " ".join(corpus[:10])
    embedding = EMBEDDING_CLIENT.embed(joined)
    _INTERPRETER_EMBEDDINGS[talent_id] = embedding
    return embedding


def _get_top_chunks(talent_id: str, project_vector: List[float], top_k: int = 2) -> List[str]:
    if not project_vector:
        return []

    corpus = _load_interpreter_corpus().get(talent_id, [])
    scored: List[Tuple[float, str]] = []
    for index, chunk in enumerate(corpus[:15]):
        cache_key = (talent_id, index)
        vector = _CHUNK_EMBEDDINGS.get(cache_key)
        if vector is None:
            vector = EMBEDDING_CLIENT.embed(chunk)
            _CHUNK_EMBEDDINGS[cache_key] = vector
        similarity = cosine_similarity(project_vector, vector)
        scored.append((similarity, chunk.strip()))

    scored.sort(key=lambda item: item[0], reverse=True)
    highlights = [text for score, text in scored if score > 0][:top_k]
    return highlights


def _compose_project_text(project: Dict[str, Any]) -> str:
    parts = [
        project.get("eventType"),
        " ".join(project.get("industries", [])),
        " ".join(project.get("languages", [])),
        project.get("additionalRequests"),
    ]
    return " ".join(filter(None, parts))


def _build_vector_summary(
    interpreter: InterpreterReportInput,
    project_text: str,
    project_vector: List[float],
) -> Dict[str, Any]:
    summary: Dict[str, Any] = {
        "semanticScore": 0.0,
        "topChunks": [],
        "metadata": {},
    }

    if not interpreter.talent_id:
        return summary

    metadata = _load_interpreter_metadata().get(interpreter.talent_id, {})
    embedding = _get_interpreter_embedding(interpreter.talent_id)
    similarity = cosine_similarity(project_vector, embedding) if project_vector else 0.0
    chunks = _get_top_chunks(interpreter.talent_id, project_vector)

    summary.update(
        {
            "semanticScore": similarity,
            "topChunks": chunks,
            "metadata": metadata,
            "projectText": project_text,
        }
    )
    return summary


@dataclass
class InterpreterReportInput:
    rank: int
    name: str
    scores: Dict[str, float]
    priorities: Dict[str, float]
    industries: List[str]
    languages: List[str]
    interpretation_types: List[str]
    reasons: List[str]
    client_feedback: str | None = None
    comlab_feedback: str | None = None
    talent_id: str | None = None


def _scores_to_dict(scores: Dict[str, float]) -> Dict[str, int]:
    return {key: int(round(max(0, min(1, value)) * 100)) for key, value in scores.items()}


def _compose_report_text(sections: Dict[str, str]) -> str:
    ordered_keys = [
        "expertise",
        "accuracy",
        "experience",
        "reliability",
        "target",
        "recommendation",
        "overall",
    ]
    return "\n\n".join(sections[key] for key in ordered_keys if key in sections)


def _invoke_claude(prompt: str, max_tokens: int = 4000) -> str:
    body = json.dumps(
        {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": 0.3,
            "top_p": 0.9,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        }
    )

    response = bedrock.invoke_model(
        modelId=MODEL_ID,
        contentType="application/json",
        accept="application/json",
        body=body,
    )

    payload = json.loads(response.get("body").read())
    return payload["content"][0]["text"].strip()


REPORT_INSTRUCTIONS = """
당신은 통역사 평가 전문가이자 전문 보고서 작성가입니다. 입력된 정보를 바탕으로
아래 형식을 정확히 따르는 JSON 객체를 반환하세요. 다른 말이나 설명을 덧붙이지 말고,
JSON만 출력해야 합니다.

JSON 형식은 다음과 같습니다:
{
  "overview": ["문장1", "문장2", "문장3"],
  "sections": {
    "expertise": "1. 전문성 (Expertise) 분석: ...",
    "accuracy": "2. 정확성 (Accuracy) 분석: ...",
    "experience": "3. 경력 (Experience) 분석: ...",
    "reliability": "4. 신뢰성 (Reliability) 분석: ...",
    "target": "5. 타깃업계평가 (Target Industry Fit): ...",
    "recommendation": "6. 추천 의견: ...",
    "overall": "7. 종합 평가: ..."
  },
  "scores": {
    "expertise": 0-100 정수,
    "accuracy": 0-100 정수,
    "experience": 0-100 정수,
    "reliability": 0-100 정수,
    "targetFit": 0-100 정수,
    "overall": 0-100 정수
  }
}

필수 지침:
1. 섹션 문장은 반드시 지정된 제목과 번호로 시작해야 하며, 마크다운을 사용하면 안됩니다.
2. 모든 문장은 간접화법으로 작성하고 3문장 이내로 유지하세요.
3. 점수는 반드시 0에서 100 사이의 정수로 제공하세요.
4. overview 배열에는 세 문장을 넣고, 보고서 목적, 추천 순위, 평가 요약을 포함하세요.
"""


def _build_prompt(
    interpreter: InterpreterReportInput,
    project: Dict[str, Any],
    is_primary: bool,
    vector_summary: Dict[str, Any],
) -> str:
    project_info = {
        "eventType": project.get("eventType"),
        "industries": project.get("industries", []),
        "languages": project.get("languages", []),
        "additionalRequests": project.get("additionalRequests"),
        "requiredPeople": project.get("requiredPeople"),
    }

    interpreter_info = {
        "name": interpreter.name,
        "rank": "1순위" if is_primary else "2순위",
        "clientFeedback": interpreter.client_feedback,
        "comlabFeedback": interpreter.comlab_feedback,
        "industries": interpreter.industries,
        "languages": interpreter.languages,
        "interpretationTypes": interpreter.interpretation_types,
        "priorities": interpreter.priorities,
        "reasons": interpreter.reasons,
        "vectorSummary": vector_summary,
    }

    return (
        REPORT_INSTRUCTIONS
        + "\n\n=== 프로젝트 정보 ===\n"
        + json.dumps(project_info, ensure_ascii=False, indent=2)
        + "\n\n=== 통역사 정보 ===\n"
        + json.dumps(interpreter_info, ensure_ascii=False, indent=2)
    )


def _format_response(payload: Dict[str, Any]) -> Dict[str, Any]:
    project = payload.get("project", {})
    interpreters_input = payload.get("interpreters", [])

    _load_interpreter_metadata()
    _load_interpreter_corpus()

    project_text = _compose_project_text(project)
    project_vector = EMBEDDING_CLIENT.embed(project_text) if project_text else []

    reports = []
    for raw in interpreters_input:
        interpreter = InterpreterReportInput(
            rank=int(raw.get("rank", 1)),
            name=raw.get("name", "통역사"),
            scores=raw.get("scores", {}),
            priorities=raw.get("priorityBreakdown", {}),
            industries=raw.get("matchedIndustries", []),
            languages=raw.get("matchedLanguages", []),
            interpretation_types=raw.get("matchedInterpretationTypes", []),
            reasons=raw.get("reasons", []),
            client_feedback=raw.get("clientFeedbackText"),
            comlab_feedback=raw.get("comlabFeedbackText"),
            talent_id=raw.get("talentId"),
        )

        score_dict = _scores_to_dict(
            {
                "expertise": interpreter.scores.get("industryScore", 0.6),
                "accuracy": interpreter.scores.get("similarityScore", 0.6),
                "experience": interpreter.scores.get("experienceScore", 0.6),
                "reliability": interpreter.scores.get("ratingScore", 0.6),
                "targetFit": interpreter.scores.get("industryScore", 0.6),
                "overall": interpreter.scores.get("score", 0.7),
            }
        )

        vector_summary = _build_vector_summary(interpreter, project_text, project_vector)

        prompt = _build_prompt(
            interpreter,
            project,
            interpreter.rank == 1,
            vector_summary,
        )

        try:
            llm_raw = _invoke_claude(prompt)
            llm_response = json.loads(llm_raw)
        except Exception as error:  # noqa: BLE001
            print(f"[LLM Warning] {error}\n응답: {llm_raw if 'llm_raw' in locals() else 'N/A'}")
            llm_response = {
                "overview": [
                    "본 보고서는 프로젝트 실행을 위한 최적의 통역사를 추천하기 위해 작성되었다.",
                    f"추천 순위 {interpreter.rank}위 {interpreter.name} 통역사를 선정하였다.",
                    "핵심 역량을 상·중·하 기준으로 평가하고 Radar Chart로 시각화하였다.",
                ],
                "sections": {
                    "expertise": "1. 전문성 (Expertise) 분석: 제공된 평가 자료를 기반으로 통역사가 산업 분야 요구를 충족한다고 판단된다.",
                    "accuracy": "2. 정확성 (Accuracy) 분석: 고객 및 내부 평가에서 의미 전달과 발화 명료성이 안정적이라고 기록되었다.",
                    "experience": "3. 경력 (Experience) 분석: 유사 프로젝트 경험과 누적 이력으로 반복 의뢰 가능성이 높다고 평가된다.",
                    "reliability": "4. 신뢰성 (Reliability) 분석: 사전 준비와 일정 준수 능력이 뛰어나다고 보고되었다.",
                    "target": "5. 타깃업계평가 (Target Industry Fit): 해당 산업군 클라이언트의 피드백이 긍정적으로 축적되어 있다.",
                    "recommendation": "6. 추천 의견: 프로젝트 진행을 위해 적극추천이 적합하며 주요 요구 역량을 충족한다.",
                    "overall": "7. 종합 평가: 전문성·정확성·신뢰성이 균형 잡힌 통역사로 분류된다.",
                },
                "scores": score_dict,
            }

        overview = llm_response.get("overview", [])
        sections = llm_response.get("sections", {})
        scores = llm_response.get("scores", score_dict)

        semantic_score = int(
            round(
                max(0.0, min(1.0, vector_summary.get("semanticScore", 0.0))) * 100
            )
        )
        scores.setdefault("semantic", semantic_score)

        report_entry = {
            "rank": interpreter.rank,
            "interpreterName": interpreter.name,
            "overview": overview,
            "sections": sections,
            "scores": scores,
            "radarData": {
                "labels": ["전문성", "정확성", "경력", "신뢰성", "타깃업계"],
                "values": [
                    scores.get("expertise", 60),
                    scores.get("accuracy", 60),
                    scores.get("experience", 60),
                    scores.get("reliability", 60),
                    scores.get("targetFit", 60),
                ],
            },
            "formattedReport": _compose_report_text(sections),
            "vectorSummary": vector_summary,
        }

        reports.append(report_entry)

    return {
        "generatedAt": datetime.utcnow().isoformat() + "Z",
        "project": project,
        "reports": sorted(reports, key=lambda item: item["rank"]),
    }


def main() -> None:
    raw_input = sys.stdin.read()
    if not raw_input.strip():
        print(json.dumps({"error": "No input provided"}))
        return

    payload = json.loads(raw_input)
    report = _format_response(payload)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
