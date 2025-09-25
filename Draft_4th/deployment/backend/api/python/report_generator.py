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

from html import escape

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


def _invoke_claude(prompt: str, max_tokens: int = 15000) -> str:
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


def _render_html(report_bundle: Dict[str, Any]) -> str:
    project = report_bundle.get("project", {})
    reports = report_bundle.get("reports", [])
    generated_at = report_bundle.get("generatedAt") or datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

    if not reports:
        return "<!DOCTYPE html><html lang=\"ko\"><head><meta charset=\"UTF-8\" /><title>추천 보고서</title></head><body><h1>추천 결과가 없습니다.</h1></body></html>"

    def sentences_to_html_lines(sentences: List[str]) -> str:
        return "<br>".join(escape(sentence) for sentence in sentences if sentence)

    def sections_to_html(sections: Dict[str, str]) -> str:
        return "<br><br>".join(escape(text) for text in sections.values() if text)

    def score_map(raw_scores: Dict[str, Any]) -> Dict[str, int]:
        def to_int(value: Any) -> int:
            try:
                numeric = int(float(value))
                return max(0, min(100, numeric))
            except (TypeError, ValueError):
                return 0

        return {
            "technical_expertise": to_int(raw_scores.get("expertise")),
            "language_proficiency": to_int(raw_scores.get("accuracy")),
            "client_satisfaction": to_int(raw_scores.get("experience")),
            "field_response": to_int(raw_scores.get("reliability")),
            "project_fit": to_int(raw_scores.get("targetFit")),
            "overall_score": to_int(raw_scores.get("overall")),
        }

    def radar_values(score_dict: Dict[str, int], metric_keys: List[str]) -> str:
        return ", ".join(str(score_dict[key]) for key in metric_keys)

    primary = reports[0]
    secondary = reports[1] if len(reports) > 1 else None

    primary_scores_raw = primary.get("scores", {})
    primary_scores = score_map(primary_scores_raw)
    secondary_scores_raw = secondary.get("scores", {}) if secondary else {}
    secondary_scores = score_map(secondary_scores_raw) if secondary else {
        "technical_expertise": 0,
        "language_proficiency": 0,
        "client_satisfaction": 0,
        "field_response": 0,
        "project_fit": 0,
        "overall_score": 0,
    }

    primary_overview_html = sentences_to_html_lines(primary.get("overview", []))
    primary_sections_html = sections_to_html(primary.get("sections", {})) or "데이터가 없습니다."

    if secondary:
        secondary_sections_html = sections_to_html(secondary.get("sections", {})) or "데이터가 없습니다."
        secondary_overview_html = sentences_to_html_lines(secondary.get("overview", []))
    else:
        secondary_sections_html = "추천할 추가 통역사가 없습니다."
        secondary_overview_html = ""

    project_title = escape(project.get("eventType") or "프로젝트")
    project_industries = ", ".join(project.get("industries", []))
    project_languages = ", ".join(project.get("languages", []))
    project_summary = " · ".join(filter(None, [project_industries, project_languages]))

    subtitle = f"{project_title} - {escape(project_summary)}" if project_summary else project_title
    primary_name = escape(primary.get("interpreterName", "1순위 추천 통역사"))
    secondary_name = escape(secondary.get("interpreterName", "2순위 추천 통역사")) if secondary else ""

    primary_dataset = ""
    secondary_dataset = ""

    metric_definitions = [
        {
            "key": "technical_expertise",
            "label": "전문성 (Expertise)",
            "tokens": ["전문성", "expertise"],
        },
        {
            "key": "language_proficiency",
            "label": "정확성 (Accuracy)",
            "tokens": ["정확성", "accuracy"],
        },
        {
            "key": "client_satisfaction",
            "label": "경력 (Experience)",
            "tokens": ["경력", "experience"],
        },
        {
            "key": "field_response",
            "label": "신뢰성 (Reliability)",
            "tokens": ["신뢰성", "reliability"],
        },
        {
            "key": "project_fit",
            "label": "타깃업계평가 (Target Industry Fit)",
            "tokens": ["타깃", "industry", "target"],
        },
    ]
    metrics_by_key = {definition["key"]: definition for definition in metric_definitions}

    def resolve_metric_key(priority_text: str) -> str:
        lowered = priority_text.lower()
        for definition in metric_definitions:
            if any(token.lower() in lowered for token in definition["tokens"]):
                return definition["key"]
        return ""

    priority_items = project.get("priorities") or []

    ordered_metric_keys: List[str] = []
    for item in priority_items:
        metric_key = resolve_metric_key(item)
        if metric_key and metric_key not in ordered_metric_keys:
            ordered_metric_keys.append(metric_key)

    for definition in metric_definitions:
        if definition["key"] not in ordered_metric_keys:
            ordered_metric_keys.append(definition["key"])

    metric_labels_js = "[" + ", ".join(
        f"'{metrics_by_key[key]['label']}'" for key in ordered_metric_keys
    ) + "]"

    evaluation_categories_html = (
        "<ul class=\"priority-list\">"
        + "".join(
            f"<li>{escape(item)}</li>" for item in priority_items
        )
        + "</ul>"
        if priority_items
        else (
            "<ul class=\"priority-list\">"
            + "".join(
                f"<li>{definition['label']}</li>" for definition in metric_definitions
            )
            + "</ul>"
        )
    )

    primary_dataset = f"{{\n                        label: '{primary_name} (1순위)',\n                        data: [{radar_values(primary_scores, ordered_metric_keys)}],\n                        backgroundColor: 'rgba(85, 132, 255, 0.22)',\n                        borderColor: '#5584FF',\n                        borderWidth: 2,\n                        pointBackgroundColor: '#5584FF',\n                        pointBorderColor: '#fff',\n                        pointHoverBackgroundColor: '#fff',\n                        pointHoverBorderColor: '#5584FF'\n                    }}"

    if secondary:
        secondary_dataset = (",") + f"\n                    {{\n                        label: '{secondary_name} (2순위)',\n                        data: [{radar_values(secondary_scores, ordered_metric_keys)}],\n                        backgroundColor: 'rgba(244, 186, 26, 0.3)',\n                        borderColor: '#F4BA1A',\n                        borderWidth: 2,\n                        pointBackgroundColor: '#F4BA1A',\n                        pointBorderColor: '#fff',\n                        pointHoverBackgroundColor: '#fff',\n                        pointHoverBorderColor: '#F4BA1A'\n                    }}"
    else:
        secondary_dataset = ""

    header_cells = ["<th>평가 항목</th>", f"<th>{primary_name}</th>"]
    if secondary:
        header_cells.append(f"<th>{secondary_name}</th>")
    header_row = "<tr>" + "".join(header_cells) + "</tr>"

    comparison_rows: List[str] = []
    for metric_key in ordered_metric_keys:
        label = metrics_by_key[metric_key]["label"]
        row_cells = [
            f"<td>{label}</td>",
            f"<td class=\"score-cell\">{primary_scores[metric_key]}</td>",
        ]
        if secondary:
            row_cells.append(
                f"<td class=\"score-cell\">{secondary_scores[metric_key]}</td>"
            )
        comparison_rows.append("<tr>" + "".join(row_cells) + "</tr>")

    comparison_rows.append(
        "<tr><td><strong>종합 점수</strong></td>"
        f"<td class=\"score-cell\"><strong>{primary_scores['overall_score']}</strong></td>"
        + (
            f"<td class=\"score-cell\"><strong>{secondary_scores['overall_score']}</strong></td>"
            if secondary
            else ""
        )
        + "</tr>"
    )

    comparison_table_html = (
        "<table class=\"comparison-table\">" + header_row + "".join(comparison_rows) + "</table>"
    )

    def build_score_rows(score_dict: Dict[str, int]) -> str:
        rows: List[str] = []
        for metric_key in ordered_metric_keys:
            label = metrics_by_key[metric_key]["label"]
            rows.append(
                f"<tr><td>{label}</td><td class=\"score-cell\">{score_dict[metric_key]}</td></tr>"
            )
        rows.append(
            f"<tr><td><strong>종합 점수</strong></td><td class=\"score-cell\"><strong>{score_dict['overall_score']}</strong></td></tr>"
        )
        return "".join(rows)

    primary_score_table_rows = build_score_rows(primary_scores)
    secondary_score_table_rows = build_score_rows(secondary_scores) if secondary else ""

    secondary_chart_section = ""
    if secondary:
        secondary_chart_section = f"""
        <div class=\"section\">
            <div class=\"recommendation-header\">
                <span class=\"rank-badge secondary\">2</span>
                <h2 class=\"recommendation-title secondary\">{secondary_name} 평가</h2>
            </div>
            <div class=\"section-title secondary-section\">AI 종합 평가</div>
            <div class=\"llm-content\">{secondary_sections_html}</div>
            <div class=\"flex-container\">
                <div class=\"chart-section\">
                    <div class=\"chart-title\">{secondary_name} 전문 역량 평가</div>
                    <div class=\"radar-wrapper\">
                        <canvas id=\"secondarySkillsRadarChart\"></canvas>
                    </div>
                </div>
                <div class=\"scores-section\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr><th>평가 항목</th><th>점수</th></tr>
                        {secondary_score_table_rows}
                    </table>
                </div>
            </div>
        </div>
        """

    secondary_radar_dataset = ""
    if secondary:
        secondary_radar_dataset = f"""
        const secondarySkillsCtx = document.getElementById('secondarySkillsRadarChart').getContext('2d');
        new Chart(secondarySkillsCtx, {{
            type: 'radar',
            data: {{
                labels: {metric_labels_js},
                datasets: [{{
                    label: '{secondary_name} (AI 평가)',
                    data: [{radar_values(secondary_scores, ordered_metric_keys)}],
                    backgroundColor: 'rgba(244, 186, 26, 0.3)',
                    borderColor: '#F4BA1A',
                    borderWidth: 2,
                    pointBackgroundColor: '#F4BA1A',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#F4BA1A'
                }}]
            }},
            options: {{
                responsive: false,
                maintainAspectRatio: false,
                animation: {{ duration: 0 }},
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ stepSize: 20 }}
                    }}
                }},
                plugins: {{ legend: {{ position: 'top' }} }}
            }}
        }});
        """

    html_content = f"""<!DOCTYPE html>
<html lang=\"ko\">
<head>
    <meta charset=\"UTF-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
    <title>핵심인력 추천 보고서: 역량비교 분석(MVP)</title>
    <script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
    <style>
        body {{
            font-family: 'Noto Sans KR', sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            background-color: #f5f5f5;
        }}
        .container {{
            width: min(100%, 96vw);
            margin: 0 auto;
            background: white;
            padding: clamp(24px, 4vw, 64px);
            border-radius: 16px;
            box-shadow: 0 6px 30px rgba(15, 23, 42, 0.12);
            box-sizing: border-box;
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #01135d;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #01135d;
            margin: 0;
            font-size: 2.2em;
        }}
        .header .subtitle {{
            color: #7f8c8d;
            font-size: 1.1em;
            margin-top: 10px;
        }}
        .section {{
            margin-bottom: 30px;
        }}
        .section-title {{
            background: #34495e;
            color: white;
            padding: 10px 20px;
            margin: 20px 0 15px 0;
            border-radius: 5px;
            font-weight: bold;
            font-size: 1.2em;
        }}
        .primary-section {{ background: #01135D; }}
        .secondary-section {{ background: #2c3e50; }}
        .chart-container {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            flex-wrap: wrap;
            gap: clamp(24px, 3vw, 48px);
            margin: 40px 0;
        }}
        .chart-wrapper {{
            flex: 1 1 420px;
            min-width: 360px;
            max-width: none;
            display: flex;
            justify-content: center;
        }}
        .chart-title {{
            text-align: center;
            font-weight: bold;
            color: #01135d;
            margin-bottom: 15px;
            font-size: 1.1em;
        }}
        .llm-content {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #01135D;
            margin: 15px 0;
            font-size: 1.05em;
            line-height: 1.7;
        }}
        .flex-container {{
            display: flex;
            justify-content: space-between;
            align-items: stretch;
            gap: clamp(24px, 3vw, 48px);
            margin: 40px 0;
            flex-wrap: wrap;
        }}
        .chart-section {{
            flex: 1 1 420px;
            display: flex;
            flex-direction: column;
        }}
        .scores-section {{
            flex: 1 1 420px;
        }}
        .score-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        .score-table th, .score-table td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: left;
        }}
        .score-table th {{
            background-color: #f8f9fa;
            font-weight: bold;
        }}
        .score-cell {{
            font-weight: bold;
            color: #01135D;
        }}
        .recommendation-header {{
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 20px;
        }}
        .rank-badge {{
            display: inline-block;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background-color: #01135D;
            color: white;
            text-align: center;
            line-height: 40px;
            font-weight: bold;
            font-size: 1.2em;
        }}
        .rank-badge.secondary {{ background-color: #2c3e50; }}
        .recommendation-title {{
            margin: 0;
            font-size: 1.8em;
            color: #01135D;
        }}
        .recommendation-title.secondary {{ color: #2c3e50; }}
        .combined-chart-section {{
            margin-bottom: 40px;
        }}
        .combined-chart-layout {{
            display: flex;
            flex-wrap: wrap;
            gap: 24px;
            align-items: stretch;
        }}
        .combined-chart-layout > * {{
            flex: 1 1 300px;
            min-width: 260px;
        }}
        .comparison-table-wrapper,
        .priority-wrapper {{
            background: #ffffff;
            border: 1px solid #e0e6ef;
            border-radius: 18px;
            padding: 20px 24px;
            box-shadow: 0 6px 18px rgba(1, 19, 93, 0.06);
        }}
        .comparison-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.95em;
            margin-top: 12px;
        }}
        .comparison-table th,
        .comparison-table td {{
            border-bottom: 1px solid #e6ebf5;
            padding: 10px 14px;
            text-align: center;
        }}
        .comparison-table th:first-child,
        .comparison-table td:first-child {{
            text-align: left;
            font-weight: 600;
        }}
        .comparison-table tr:last-child td {{
            border-bottom: none;
        }}
        .priority-list {{
            margin: 12px 0 0;
            padding-left: 18px;
            color: #34495e;
            line-height: 1.6;
            list-style: disc;
        }}
        .priority-list li {{
            margin-bottom: 6px;
        }}
        .empty-priority {{
            margin-top: 12px;
            color: #7f8c8d;
        }}
        .combined-chart-container .chart-section {{
            height: 360px;
        }}
        .radar-wrapper {{
            position: relative;
            width: min(100%, 360px);
            height: 360px;
            overflow: hidden;
        }}
        .radar-wrapper canvas {{
            position: absolute;
            inset: 0;
            width: 100% !important;
            height: 100% !important;
        }}
        .footer {{
            text-align: center;
            color: #7f8c8d;
            font-size: 0.9em;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
        }}
        @media (max-width: 768px) {{
            .flex-container {{ flex-direction: column; }}
            .chart-wrapper {{ min-width: 260px; }}
            .combined-chart-container {{ flex-direction: column; }}
        .combined-chart-layout {{ flex-direction: column; }}
        .combined-chart-layout .radar-wrapper,
        .chart-section {{ height: 280px; }}
        }}
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <h1>핵심인력 추천 보고서: 역량비교 분석(MVP)</h1>
            <div class=\"subtitle\">{subtitle} - {escape(generated_at)}</div>
        </div>

        <div class=\"section\">
            <div class=\"section-title\">개요</div>
            <div class=\"llm-content\">{primary_overview_html}</div>
        </div>

        <div class=\"section combined-chart-section\">
            <div class=\"section-title\">통역사 통합 역량 비교</div>
            <div class=\"combined-chart-layout\">
                <div class=\"radar-wrapper\">
                    <canvas id=\"combinedRadarChart\"></canvas>
                </div>
                <div class=\"comparison-table-wrapper\">
                    <div class=\"section-title\">추천 통역사 종합 점수 비교</div>
                    {comparison_table_html}
                </div>
                <div class=\"priority-wrapper\">
                    <div class=\"section-title\">평가 항목</div>
                    {evaluation_categories_html}
                </div>
            </div>
        </div>

        <div class=\"section\">
            <div class=\"recommendation-header\">
                <span class=\"rank-badge\">1</span>
                <h2 class=\"recommendation-title\">{primary_name} 평가</h2>
            </div>
            <div class=\"section-title primary-section\">AI 종합 평가</div>
            <div class=\"llm-content\">{primary_sections_html}</div>
            <div class=\"flex-container\">
                <div class=\"chart-section\">
                    <div class=\"chart-title\">{primary_name} 전문 역량 평가</div>
                    <div class=\"radar-wrapper\">
                        <canvas id=\"primarySkillsRadarChart\"></canvas>
                    </div>
                </div>
                <div class=\"scores-section\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr><th>평가 항목</th><th>점수</th></tr>
                        {primary_score_table_rows}
                    </table>
                </div>
            </div>
        </div>

        {secondary_chart_section}

        <div class=\"footer\">
            <p>이 보고서는 AWS Bedrock Claude 를 활용하여 생성되었습니다.<br />
            생성 일시: {escape(generated_at)} | 모델: {escape(MODEL_ID)}</p>
        </div>
    </div>

    <script>
        const primarySkillsCtx = document.getElementById('primarySkillsRadarChart').getContext('2d');
        new Chart(primarySkillsCtx, {{
            type: 'radar',
            data: {{
                labels: {metric_labels_js},
                datasets: [{{
                    label: '{primary_name} (AI 평가)',
                    data: [{radar_values(primary_scores, ordered_metric_keys)}],
                    backgroundColor: 'rgba(102, 126, 234, 0.2)',
                    borderColor: 'rgba(102, 126, 234, 1)',
                    borderWidth: 2,
                    pointBackgroundColor: 'rgba(102, 126, 234, 1)',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: 'rgba(102, 126, 234, 1)'
                }}]
            }},
            options: {{
                responsive: false,
                maintainAspectRatio: false,
                animation: {{ duration: 0 }},
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ stepSize: 20 }}
                    }}
                }},
                plugins: {{ legend: {{ position: 'top' }} }}
            }}
        }});

        {secondary_radar_dataset}

        const combinedRadarCtx = document.getElementById('combinedRadarChart').getContext('2d');
        new Chart(combinedRadarCtx, {{
            type: 'radar',
            data: {{
                labels: {metric_labels_js},
                datasets: [
                    {primary_dataset}{secondary_dataset}
                ]
            }},
            options: {{
                responsive: false,
                maintainAspectRatio: false,
                animation: {{ duration: 0 }},
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ stepSize: 20 }}
                    }}
                }},
                plugins: {{
                    legend: {{ position: 'top' }}
                }}
            }}
        }});
    </script>
</body>
</html>"""

    return html_content


def main() -> None:
    raw_input = sys.stdin.read()
    if not raw_input.strip():
        print(json.dumps({"error": "No input provided"}))
        return

    payload = json.loads(raw_input)
    report = _format_response(payload)
    html_report = _render_html(report)
    print(html_report)


if __name__ == "__main__":
    main()
