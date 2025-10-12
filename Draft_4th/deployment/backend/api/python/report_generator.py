#!/usr/bin/env python3
"""Generate interpreter recommendation reports in the legacy CommuniLab style."""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from html import escape
from typing import Any, Dict, List, Optional

import boto3

BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")
BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_REPORT_MODEL_ID",
    os.getenv("BEDROCK_MODEL_ID", "arn:aws:bedrock:us-east-1:602229900482:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0"),
)
BEDROCK_INFERENCE_PROFILE_ARN = os.getenv("BEDROCK_INFERENCE_PROFILE_ARN", BEDROCK_MODEL_ID if BEDROCK_MODEL_ID.startswith("arn:") else "")
BEDROCK_ENABLED = os.getenv("ENABLE_BEDROCK", "true").lower() not in {"false", "0", "off"}
BEDROCK_MAX_TOKENS = int(os.getenv("REPORT_LLM_MAX_TOKENS", "2000"))
BEDROCK_TEMPERATURE = float(os.getenv("REPORT_LLM_TEMPERATURE", "0.2"))
BEDROCK_TOP_P = float(os.getenv("REPORT_LLM_TOP_P", "0.9"))

_bedrock_client = None

DEFAULT_METRIC_ORDER = [
    "expertise",
    "accuracy",
    "experience",
    "reliability",
    "targetFit",
]

METRIC_DESCRIPTIONS = {
    "expertise": "전문 분야 지식과 전문 용어 이해도를 평가합니다.",
    "accuracy": "의미 전달 충실도와 발화 명료성을 측정합니다.",
    "experience": "프로젝트 수행 경험의 양과 최신성을 반영합니다.",
    "reliability": "협업 태도, 준비성, 일정 준수 능력을 평가합니다.",
    "targetFit": "요구 산업과의 적합도를 종합적으로 분석합니다.",
}

METRIC_LABELS = {
    "expertise": "전문성",
    "accuracy": "정확성",
    "experience": "경력",
    "reliability": "신뢰성",
    "targetFit": "타깃업계평가",
}

OVERVIEW_PROMPT_TEMPLATE = (
    "다음 통역사 정보를 바탕으로 CommuniLab 통역사 추천 보고서의 개요 문장 3줄을 작성해주세요.\n"
    "아래 형식을 반드시 지켜주세요:\n"
    "1. 본 보고서는 CommuniLab이 선별한 최고의 통역사를 제안하기 위한 목적의 문서입니다.\n"
    "2. 추천 순위 {rank_label} {interpreter_name} 통역사를 중심 후보로 소개합니다.\n"
    "3. 해당 전문가의 주요 강점을 '상·중·하' 기준으로 평가하고 레이더 차트로 시각화했습니다.\n"
    "이 세 문장만 작성해주세요.\n"
    "**통역사 정보:**\n"
    "- 이름: {interpreter_name}\n"
    "- 고객 평가: {client_rating}\n"
    "- 현장 평가: {field_rating}\n"
    "- 전문 분야: {specialties}\n"
    "- 주요 키워드: {keywords}\n"
)

COMPREHENSIVE_OVERVIEW_PROMPT_TEMPLATE = (
    "다음 2명의 추천 통역사 정보를 바탕으로 종합 개요를 3문장 이내로 작성해주세요.\n"
    "프로젝트 요구사항과 두 후보의 핵심 강점을 간결하게 요약하세요.\n\n"
    "**프로젝트 정보:**\n"
    "- 프로젝트: {project_title}\n"
    "- 산업 분야: {industries}\n"
    "- 통역 언어: {languages}\n"
    "- 추가 요구사항: {additional_requests}\n\n"
    "**1순위 후보: {primary_name}**\n"
    "- 전문 분야: {primary_specialties}\n"
    "- 고객 평가: {primary_rating}\n"
    "- 핵심 강점: {primary_keywords}\n\n"
    "**2순위 후보: {secondary_name}**\n"
    "- 전문 분야: {secondary_specialties}\n"
    "- 고객 평가: {secondary_rating}\n"
    "- 핵심 강점: {secondary_keywords}\n\n"
    "다음 형식으로 작성하세요:\n"
    "1. 본 보고서는 [프로젝트명]을 위한 최적의 통역사 2명을 추천합니다.\n"
    "2. 1순위 [이름]과 2순위 [이름]은 [공통 강점] 분야에서 검증된 전문성을 보유하고 있습니다.\n"
    "3. 각 후보의 역량을 5가지 평가 항목으로 분석하고 레이더 차트로 비교했습니다.\n"
)

EVALUATION_PROMPT_TEMPLATE = (
    "당신은 통역사 평가 전문가입니다. 다음 정보를 바탕으로 {interpreter_name} 통역사에 대한 "
    "완전한 평가 보고서를 작성해주세요.\n"
    "이 통역사는 {rank_phrase} 추천 인력으로 평가됩니다.\n\n"
    "**1차 평가 점수 (정량적 분석 기반):**\n"
    "- 전문성: {base_expertise}점\n"
    "- 정확성: {base_accuracy}점\n"
    "- 경력: {base_experience}점\n"
    "- 신뢰성: {base_reliability}점\n"
    "- 타깃업계평가: {base_targetFit}점\n\n"
    "**정성적 피드백:**\n"
    "- 고객 피드백: {client_feedback}\n"
    "- 현장 평가 의견: {field_feedback}\n\n"
    "**점수 조정 규칙:**\n"
    "1. 위 1차 점수를 기준으로, 정성적 피드백을 분석하여 각 항목당 최대 ±10점 범위 내에서 조정하세요.\n"
    "2. 피드백이 매우 긍정적이면 +5~10점, 긍정적이면 +2~5점 가능합니다.\n"
    "3. 피드백이 부정적이면 -2~5점, 매우 부정적이면 -5~10점 가능합니다.\n"
    "4. 피드백이 중립적이거나 정보가 부족하면 1차 점수를 그대로 유지하세요.\n"
    "5. {rank_phrase}이므로 최종 점수가 다른 후보보다 {rank_constraint}.\n\n"
    "**통역사 정보:**\n"
    "- 이름: {interpreter_name}\n"
    "- 고객 평가: {client_rating}\n"
    "- 현장 평가: {field_rating}\n"
    "- 전문 분야: {specialties}\n"
    "- 주요 키워드: {keywords}\n"
    "- 평가 순위: {rank_phrase}\n\n"
    "**프로젝트 요구사항:**\n"
    "- 프로젝트: {project_title}\n"
    "- 산업 분야: {project_industries}\n"
    "- 통역 언어: {project_languages}\n"
    "- 추가 요청사항: {project_requests}\n\n"
    "**중요한 형식 지시사항:**\n"
    "1. 절대로 마크다운 형식(#, ##, ###)을 사용하지 마세요.\n"
    "2. 섹션 제목은 반드시 '1. 전문성 분석:' 형태로만 표기하고 그 뒤에 바로 내용이 이어지도록 하세요. 또한, 1.전문성 분석:으로 시작하고 별도의 제목은 만들지 마세요. \n" 
    "3. 각 섹션 사이에는 빈 줄을 하나만 넣으세요.\n"
    "4. 반드시 간접화법으로 작성하세요. 직접 인용이나 따옴표를 최소화하고, 정보를 요약하여 간결하게 전달하세요.\n"
    "5. 문장은 3줄 이내로 간결하게 작성하고, 불필요한 수식어를 제거하세요.\n"
    "6. **절대로 점수를 평가 문장에 포함하지 마세요. '85점', '높은 점수' 같은 표현 금지. 점수는 SCORES_START 섹션에만 제공합니다.**\n"
    "7. '평가 수준: 상/중/하' 같은 표현을 사용하지 마세요. 순수하게 평가 내용만 서술하세요.\n\n"
    "**작성 요청사항:**\n"
    "1. 전문성 분석: 200~250자 내외로 작성하세요. **점수 언급 없이** 피드백과 경험을 근거로 서술하세요.\n"
    "2. 정확성 분석: 200~250자 내외로 작성하세요. **점수 언급 없이** 서술하세요.\n"
    "3. 경력 분석: 200~250자 내외로 작성하세요. **점수 언급 없이** 서술하세요.\n"
    "4. 신뢰성 분석: 200~250자 내외로 작성하세요. **점수 언급 없이** 서술하세요.\n"
    "5. 타깃업계평가: 200~250자 내외로 작성하세요. **점수 언급 없이** 서술하세요.\n"
    "6. 추천 의견: 150~200자 내외로 추천 사유를 명시하세요.\n"
    "7. 종합 평가: 300~400자 내외로 작성하여 강점과 개선점을 균형 있게 정리하세요. **점수 언급 없이** 서술하세요.\n\n"
    "**점수 평가 (별도 형식):**\n"
    "마지막에 반드시 아래 형식으로 조정된 최종 점수만 제공하세요:\n"
    "SCORES_START\n"
    "expertise: _\n"
    "accuracy: _\n"
    "experience: _\n"
    "reliability: _\n"
    "targetFit: _\n"
    "overall: _\n"
    "SCORES_END\n"
)


def _get_bedrock_client() -> Optional[Any]:
    global _bedrock_client
    if not BEDROCK_ENABLED:
        return None
    if _bedrock_client is None:
        _bedrock_client = boto3.client(
            service_name="bedrock-runtime",
            region_name=BEDROCK_REGION,
        )
    return _bedrock_client


def _invoke_bedrock(prompt: str, max_tokens: int = BEDROCK_MAX_TOKENS) -> Optional[str]:
    client = _get_bedrock_client()
    if client is None:
        return None
    try:
        request_kwargs = {
            "accept": "application/json",
            "contentType": "application/json",
            "body": json.dumps(
                {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": max_tokens,
                    "temperature": BEDROCK_TEMPERATURE,
                    "top_p": BEDROCK_TOP_P,
                    "messages": [{"role": "user", "content": prompt}],
                }
            ),
        }

        if BEDROCK_INFERENCE_PROFILE_ARN:
            request_kwargs["inferenceProfileArn"] = BEDROCK_INFERENCE_PROFILE_ARN
        else:
            request_kwargs["modelId"] = BEDROCK_MODEL_ID

        response = client.invoke_model(**request_kwargs)
        payload = json.loads(response.get("body").read())
        content = payload.get("content") or []
        if content:
            return content[0].get("text", "").strip()
    except Exception as error:  # noqa: BLE001
        print(f"[Report LLM] Bedrock 호출 오류: {error}", file=sys.stderr)
    return None


def _clamp_score(value: Any) -> int:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = 0.0
    return int(round(max(0.0, min(100.0, numeric))))


def _parse_llm_scores(llm_text: str) -> Dict[str, int]:
    """Parse scores from LLM evaluation text with SCORES_START/SCORES_END markers."""
    scores = {}
    try:
        if "SCORES_START" in llm_text and "SCORES_END" in llm_text:
            start_idx = llm_text.find("SCORES_START") + len("SCORES_START")
            end_idx = llm_text.find("SCORES_END")
            scores_section = llm_text[start_idx:end_idx].strip()

            for line in scores_section.split("\n"):
                line = line.strip()
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip()
                    value = value.strip()
                    try:
                        scores[key] = int(float(value))
                    except (ValueError, TypeError):
                        pass
    except Exception as error:  # noqa: BLE001
        print(f"[Report] 점수 파싱 오류: {error}", file=sys.stderr)

    return scores


def _remove_scores_section(llm_text: str) -> str:
    """Remove SCORES_START/SCORES_END section from evaluation text."""
    if "SCORES_START" in llm_text:
        start_idx = llm_text.find("SCORES_START")
        # Find the end marker, or just cut from SCORES_START if not found
        if "SCORES_END" in llm_text:
            end_idx = llm_text.find("SCORES_END") + len("SCORES_END")
            return (llm_text[:start_idx] + llm_text[end_idx:]).strip()
        return llm_text[:start_idx].strip()
    return llm_text


def _ensure_list(value: Any) -> List[str]:
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _join_or_default(values: List[str], default: str = "정보 없음") -> str:
    return ", ".join(values) if values else default


def _sanitize(text: Any, default: str = "정보 없음") -> str:
    if isinstance(text, str) and text.strip():
        return text.strip()
    return default


def _build_profile_context(interpreter: Dict[str, Any], project: Dict[str, Any], score_dict: Dict[str, int]) -> Dict[str, str]:
    interpreter_profile = interpreter.get("interpreter", {})
    profile_block = interpreter.get("profile", {})
    summary = interpreter.get("profileSummary", {})

    specialties = _ensure_list(profile_block.get("specializationTags") or interpreter_profile.get("specializationTags"))
    keywords = _ensure_list(interpreter_profile.get("keywords"))

    rank = interpreter.get("rank", 0)
    rank_constraint = "높아야 합니다" if rank == 1 else "1순위보다 낮아야 합니다"

    return {
        "interpreter_name": interpreter.get("name", "통역사"),
        "client_rating": _sanitize(interpreter_profile.get("clientFeedbackRating"), "중"),
        "field_rating": _sanitize(interpreter_profile.get("comlabFeedbackRating"), "중"),
        "specialties": _join_or_default(specialties),
        "keywords": _join_or_default(keywords),
        "client_feedback": _sanitize(interpreter.get("clientFeedbackText") or summary.get("clientFeedback")),
        "field_feedback": _sanitize(interpreter.get("comlabFeedbackText") or summary.get("comlabFeedback")),
        "resume": _sanitize(summary.get("work") or interpreter_profile.get("profileText"), "이력 정보 없음"),
        "project_title": _sanitize(project.get("eventType"), "프로젝트"),
        "project_industries": _join_or_default(_ensure_list(project.get("industries"))),
        "project_languages": _join_or_default(_ensure_list(project.get("languages"))),
        "project_requests": _sanitize(project.get("additionalRequests")),
        "rank_label": f"{rank}위",
        "stage_label": "1차" if rank == 1 else "2차",
        "rank_phrase": "1순위 추천 인력" if rank == 1 else "2순위 추천 인력",
        "rank_constraint": rank_constraint,
        "base_expertise": score_dict.get("expertise", 0),
        "base_accuracy": score_dict.get("accuracy", 0),
        "base_experience": score_dict.get("experience", 0),
        "base_reliability": score_dict.get("reliability", 0),
        "base_targetFit": score_dict.get("targetFit", 0),
        "score_dict": score_dict,
    }


def _generate_overview_text(interpreter: Dict[str, Any], project: Dict[str, Any], context: Dict[str, str]) -> Optional[str]:
    prompt = OVERVIEW_PROMPT_TEMPLATE.format(
        rank_label=context["rank_label"],
        interpreter_name=context["interpreter_name"],
        stage_label=context["stage_label"],
        client_rating=context["client_rating"],
        field_rating=context["field_rating"],
        specialties=context["specialties"],
        keywords=context["keywords"],
    )
    return _invoke_bedrock(prompt, max_tokens=800)


def _generate_comprehensive_overview(project: Dict[str, Any], interpreters: List[Dict[str, Any]]) -> Optional[str]:
    """Generate comprehensive overview for both interpreters"""
    if len(interpreters) < 2:
        return None

    primary = interpreters[0]
    secondary = interpreters[1]

    primary_profile = primary.get("interpreter", {})
    secondary_profile = secondary.get("interpreter", {})

    prompt = COMPREHENSIVE_OVERVIEW_PROMPT_TEMPLATE.format(
        project_title=_sanitize(project.get("eventType"), "프로젝트"),
        industries=_join_or_default(_ensure_list(project.get("industries"))),
        languages=_join_or_default(_ensure_list(project.get("languages"))),
        additional_requests=_sanitize(project.get("additionalRequests")),
        primary_name=primary.get("name", "통역사"),
        primary_specialties=_join_or_default(_ensure_list(primary.get("profile", {}).get("specializationTags"))),
        primary_rating=_sanitize(primary_profile.get("clientFeedbackRating"), "중"),
        primary_keywords=_join_or_default(_ensure_list(primary_profile.get("keywords")), "정보 없음")[:100],
        secondary_name=secondary.get("name", "통역사"),
        secondary_specialties=_join_or_default(_ensure_list(secondary.get("profile", {}).get("specializationTags"))),
        secondary_rating=_sanitize(secondary_profile.get("clientFeedbackRating"), "중"),
        secondary_keywords=_join_or_default(_ensure_list(secondary_profile.get("keywords")), "정보 없음")[:100],
    )
    return _invoke_bedrock(prompt, max_tokens=1000)


def _generate_evaluation_text(interpreter: Dict[str, Any], project: Dict[str, Any], context: Dict[str, str]) -> Optional[str]:
    score_context = context.get("score_dict", {})
    prompt = EVALUATION_PROMPT_TEMPLATE.format(
        interpreter_name=context["interpreter_name"],
        client_rating=context["client_rating"],
        field_rating=context["field_rating"],
        specialties=context["specialties"],
        keywords=context["keywords"],
        client_feedback=context["client_feedback"],
        field_feedback=context["field_feedback"],
        rank_phrase=context["rank_phrase"],
        rank_constraint=context.get("rank_constraint", "유연하게 조정되어야 합니다"),
        base_expertise=context.get("base_expertise", score_context.get("expertise", 0)),
        base_accuracy=context.get("base_accuracy", score_context.get("accuracy", 0)),
        base_experience=context.get("base_experience", score_context.get("experience", 0)),
        base_reliability=context.get("base_reliability", score_context.get("reliability", 0)),
        base_targetFit=context.get("base_targetFit", score_context.get("targetFit", 0)),
        project_title=context["project_title"],
        project_industries=context["project_industries"],
        project_languages=context["project_languages"],
        project_requests=context["project_requests"],
    )
    return _invoke_bedrock(prompt, max_tokens=BEDROCK_MAX_TOKENS)


def _html_from_lines(text: str) -> str:
    lines = [escape(line.strip()) for line in text.splitlines() if line.strip()]
    return "<br>".join(lines) if lines else "평가 설명이 제공되지 않았습니다."


def _html_from_paragraphs(text: str) -> str:
    escaped = escape(text.strip())
    return escaped.replace("\n\n", "<br><br>").replace("\n", "<br>") if escaped else "세부 평가가 제공되지 않았습니다."


def _sections_to_html(sections: Dict[str, str]) -> str:
    ordered_keys = [
        "expertise",
        "accuracy",
        "experience",
        "reliability",
        "target",
        "recommendation",
        "overall",
    ]
    paragraphs = [escape(sections[key]) for key in ordered_keys if sections.get(key)]
    return "<br><br>".join(paragraphs) if paragraphs else "세부 평가가 제공되지 않았습니다."


def _resolve_metric_order(priority_items: List[str]) -> List[str]:
    order: List[str] = []
    for item in priority_items:
        lowered = item.lower()
        for metric in DEFAULT_METRIC_ORDER:
            tokens = METRIC_DESCRIPTIONS[metric].lower().split()
            if any(token in lowered for token in tokens) and metric not in order:
                order.append(metric)
                break
    for metric in DEFAULT_METRIC_ORDER:
        if metric not in order:
            order.append(metric)
    return order


def _build_score_dict(raw: Dict[str, Any]) -> Dict[str, int]:
    attr_scores = raw.get("attributeScores") or {}
    base_scores = raw.get("scores") or {}
    return {
        "expertise": _clamp_score(attr_scores.get("expertise") or base_scores.get("industryScore")),
        "accuracy": _clamp_score(attr_scores.get("accuracy") or base_scores.get("similarityScore")),
        "experience": _clamp_score(attr_scores.get("experience") or base_scores.get("experienceScore")),
        "reliability": _clamp_score(attr_scores.get("reliability") or base_scores.get("ratingScore")),
        "targetFit": _clamp_score(attr_scores.get("targetFit") or base_scores.get("industryScore")),
        "overall": _clamp_score(base_scores.get("score")),
    }


def _collect_summary_fragments(raw: Dict[str, Any]) -> List[str]:
    fragments: List[str] = []
    industries = _ensure_list(raw.get("matchedIndustries"))
    languages = _ensure_list(raw.get("matchedLanguages"))
    types = _ensure_list(raw.get("matchedInterpretationTypes"))
    if industries:
        fragments.append(f"관련 산업 경험: {', '.join(industries)}")
    if languages:
        fragments.append(f"통역 가능 언어: {', '.join(languages)}")
    if types:
        fragments.append(f"통역 유형 경험: {', '.join(types)}")
    for reason in _ensure_list(raw.get("reasons")):
        fragments.append(reason)
    return fragments


def _build_sections_text(name: str, score_dict: Dict[str, int], priority_items: List[str], summary_fragments: List[str]) -> Dict[str, str]:
    priority_summary = " · ".join(priority_items) if priority_items else "정보 없음"
    summary_text = "; ".join(summary_fragments) if summary_fragments else "추가 근거 정보가 제공되지 않았습니다."
    return {
        "expertise": (
            f"1. 전문성 (Expertise) 분석: 전문성 점수는 {score_dict['expertise']}점이며, "
            "전문 용어 이해도와 산업 지식을 중심으로 평가되었습니다."
        ),
        "accuracy": (
            f"2. 정확성 (Accuracy) 분석: 정확성 점수는 {score_dict['accuracy']}점으로, "
            "통역 품질과 의미 전달 안정성을 반영했습니다."
        ),
        "experience": (
            f"3. 경력 (Experience) 분석: 경력 점수는 {score_dict['experience']}점이며, "
            "누적 프로젝트 이력과 최신 활동 연차를 함께 고려했습니다."
        ),
        "reliability": (
            f"4. 신뢰성 (Reliability) 분석: 신뢰성 점수는 {score_dict['reliability']}점으로, "
            "협업 태도와 준비성을 기반으로 평가했습니다."
        ),
        "target": (
            f"5. 타깃업계평가 (Target Industry Fit): 업계 적합성 점수는 {score_dict['targetFit']}점이며, "
            "요구 산업과의 반복 프로젝트 경험을 기준으로 분석했습니다."
        ),
        "recommendation": (
            "6. 추천 의견: 우선순위 항목(" + priority_summary + ")을 고려했을 때, "
            f"{name} 통역사는 프로젝트 목표 달성에 적합한 후보로 평가됩니다."
        ),
        "overall": (
            f"7. 종합 평가: 최종 점수는 {score_dict['overall']}점이며, 핵심 근거는 {summary_text} 입니다."
        ),
    }


def _build_score_rows(score_dict: Dict[str, int], metric_order: List[str]) -> str:
    rows: List[str] = []
    for metric in metric_order:
        label = METRIC_LABELS[metric]
        rows.append(
            f"<tr><td>{label}</td><td class=\"score-cell\">{score_dict[metric]}</td></tr>"
        )
    rows.append(
        f"<tr><td><strong>종합 점수</strong></td><td class=\"score-cell\"><strong>{score_dict['overall']}</strong></td></tr>"
    )
    return "".join(rows)


def _build_metric_description_html(metric_order: List[str]) -> str:
    items = "".join(
        f"<li><strong>{METRIC_LABELS[key]}</strong><br>{METRIC_DESCRIPTIONS[key]}</li>"
        for key in metric_order
    )
    return f"<ul class=\"metric-desc\">{items}</ul>"


def _build_chart_dataset(name: str, values: List[int], color: str, border: str) -> str:
    value_list = ", ".join(str(v) for v in values)
    return (
        "{\n"
        f"    label: '{escape(name)}',\n"
        f"    data: [{value_list}],\n"
        f"    backgroundColor: '{color}',\n"
        f"    borderColor: '{border}',\n"
        "    borderWidth: 2,\n"
        f"    pointBackgroundColor: '{border}',\n"
        "    pointBorderColor: '#fff',\n"
        "    pointHoverBackgroundColor: '#fff',\n"
        f"    pointHoverBorderColor: '{border}'\n"
        "}"
    )


def _build_interpreter_entry(raw: Dict[str, Any], project: Dict[str, Any], metric_order: List[str]) -> Dict[str, Any]:
    # First build with original scores (fallback)
    fallback_score_dict = _build_score_dict(raw)
    summary_fragments = _collect_summary_fragments(raw)
    priority_items = _ensure_list(project.get("priorities"))
    sections = _build_sections_text(raw.get("name", "통역사"), fallback_score_dict, priority_items, summary_fragments)

    context = _build_profile_context(raw, project, fallback_score_dict)

    with ThreadPoolExecutor(max_workers=2) as executor:
        future_overview = executor.submit(_generate_overview_text, raw, project, context)
        future_evaluation = executor.submit(_generate_evaluation_text, raw, project, context)
        overview_text = future_overview.result()
        evaluation_text = future_evaluation.result()
        overview_text_plain = overview_text.strip() if overview_text else None
        evaluation_text_plain = None

    # Parse LLM scores from evaluation text
    llm_scores = {}
    if evaluation_text:
        llm_scores = _parse_llm_scores(evaluation_text)
        # Remove SCORES section from display text
        evaluation_text = _remove_scores_section(evaluation_text)
        evaluation_text_plain = evaluation_text.strip()

    # Build final score_dict: prioritize LLM scores, fallback to original
    final_score_dict = {
        "expertise": llm_scores.get("expertise", fallback_score_dict["expertise"]),
        "accuracy": llm_scores.get("accuracy", fallback_score_dict["accuracy"]),
        "experience": llm_scores.get("experience", fallback_score_dict["experience"]),
        "reliability": llm_scores.get("reliability", fallback_score_dict["reliability"]),
        "targetFit": llm_scores.get("targetFit", fallback_score_dict["targetFit"]),
        "overall": llm_scores.get("overall", fallback_score_dict["overall"]),
    }

    if overview_text:
        overview_html = _html_from_lines(overview_text)
    else:
        default_overview_lines = [
            "본 보고서는 CommuniLab이 선별한 최고의 통역사를 제안하기 위한 문서입니다.",
            f"추천 순위 {raw.get('rank', 0)}위 {raw.get('name', '통역사')} 통역사를 핵심 후보로 제시합니다.",
            "핵심 역량 점수와 레이더 차트를 통해 통역사의 강점을 시각화했습니다."
        ]
        overview_text_plain = "\n".join(default_overview_lines)
        overview_html = _html_from_lines(overview_text_plain)

    if evaluation_text:
        sections_html = _html_from_paragraphs(evaluation_text)
    else:
        sections_html = _sections_to_html(sections)
        fallback_paragraphs = [
            sections[key] for key in ["expertise", "accuracy", "experience", "reliability", "target", "recommendation", "overall"]
            if sections.get(key)
        ]
        evaluation_text_plain = "\n\n".join(fallback_paragraphs)
    if overview_text_plain is None:
        overview_text_plain = overview_text.strip() if overview_text else ""
    if evaluation_text_plain is None:
        evaluation_text_plain = evaluation_text.strip() if evaluation_text else ""

    metric_values = [final_score_dict[metric] for metric in metric_order]

    return {
        "rank": raw.get("rank", 0),
        "name": raw.get("name", "통역사"),
        "overview_html": overview_html,
        "overview_text": overview_text_plain,
        "sections_html": sections_html,
        "evaluation_text": evaluation_text_plain,
        "score_rows_html": _build_score_rows(final_score_dict, metric_order),
        "score_dict": final_score_dict,
        "chart_values": metric_values,
        "priority_items": priority_items,
        "summary_fragments": summary_fragments
    }


def _render_html(project: Dict[str, Any], entries: List[Dict[str, Any]], metric_order: List[str], overview_html: str) -> str:
    generated_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    project_title = escape(project.get("eventType") or "프로젝트")
    project_industries = ", ".join(_ensure_list(project.get("industries")))
    project_languages = ", ".join(_ensure_list(project.get("languages")))
    project_summary = "· ".join(filter(None, [project_industries, project_languages]))
    subtitle = f"{project_title} - {escape(project_summary)}" if project_summary else project_title

    primary = entries[0]
    secondary = entries[1] if len(entries) > 1 else None

    metric_labels = [METRIC_LABELS[key] for key in metric_order]
    metric_labels_js = "[" + ", ".join(f"'{label}'" for label in metric_labels) + "]"

    comparison_rows: List[str] = []
    header_cells = ["<th>평가 항목</th>", f"<th>{escape(primary['name'])}</th>"]
    if secondary:
        header_cells.append(f"<th>{escape(secondary['name'])}</th>")
    header_row = "<tr>" + "".join(header_cells) + "</tr>"

    for metric in metric_order:
        label = METRIC_LABELS[metric]
        row_cells = [
            f"<td>{label}</td>",
            f"<td class=\"score-cell\">{primary['score_dict'][metric]}</td>",
        ]
        if secondary:
            row_cells.append(
                f"<td class=\"score-cell\">{secondary['score_dict'][metric]}</td>"
            )
        comparison_rows.append("<tr>" + "".join(row_cells) + "</tr>")

    comparison_rows.append(
        "<tr><td><strong>종합 점수</strong></td>"
        f"<td class=\"score-cell\"><strong>{primary['score_dict']['overall']}</strong></td>"
        + (
            f"<td class=\"score-cell\"><strong>{secondary['score_dict']['overall']}</strong></td>"
            if secondary
            else ""
        )
        + "</tr>"
    )
    comparison_table_html = (
        "<table class=\"comparison-table\">" + header_row + "".join(comparison_rows) + "</table>"
    )

    metric_description_html = _build_metric_description_html(metric_order)
    lb, rb = '{', '}'

    primary_dataset = _build_chart_dataset(
        f"{primary['name']} (1순위)",
        primary["chart_values"],
        "rgba(85, 132, 255, 0.22)",
        "#5584FF",
    )

    if secondary:
        secondary_dataset = (
            ",\n                    "
            + _build_chart_dataset(
                f"{secondary['name']} (2순위)",
                secondary["chart_values"],
                "rgba(244, 186, 26, 0.3)",
                "#F4BA1A",
            )
        )
    else:
        secondary_dataset = ""

    primary_radar_values = ", ".join(str(value) for value in primary["chart_values"])
    secondary_chart_section = ""
    secondary_radar_dataset = ""

    if secondary:
        secondary_chart_section = f"""<div class=\"section\">
            <div class=\"section-title secondary-section\">2순위 통역사 평가</div>
            <div class=\"recommendation-header\">
                <span class=\"rank-badge secondary\">2</span>
                <h2 class=\"recommendation-title secondary\">{escape(secondary['name'])} 평가</h2>
            </div>
            <div class=\"llm-content\">{secondary['sections_html']}</div>
            <div class=\"comparison-wrapper\">
                <div class=\"comparison-column chart-column evaluation-chart\">
                    <div class=\"chart-title\">{escape(secondary['name'])} 전문 역량 평가</div>
                    <div class=\"radar-wrapper\">
                        <canvas id=\"secondarySkillsRadarChart\"></canvas>
                    </div>
                </div>
                <div class=\"comparison-column table-column evaluation-table\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr><th>평가 항목</th><th>점수</th></tr>
                        {secondary['score_rows_html']}
                    </table>
                </div>
            </div>
        </div>
        """
        secondary_radar_dataset = (
            "const secondarySkillsCtx = document.getElementById('secondarySkillsRadarChart').getContext('2d');\n"
            f"        new Chart(secondarySkillsCtx, {lb}\n"
            "            type: 'radar',\n"
            f"            data: {lb}\n"
            f"                labels: {metric_labels_js},\n"
            f"                datasets: [{lb}\n"
            f"                    label: '{escape(secondary['name'])} (2순위)',\n"
            f"                    data: [{', '.join(str(v) for v in secondary['chart_values'])}],\n"
            "                    backgroundColor: 'rgba(244, 186, 26, 0.3)',\n"
            "                    borderColor: '#F4BA1A',\n"
            "                    borderWidth: 2,\n"
            "                    pointBackgroundColor: '#F4BA1A',\n"
            "                    pointBorderColor: '#fff',\n"
            "                    pointHoverBackgroundColor: '#fff',\n"
            "                    pointHoverBorderColor: '#F4BA1A'\n"
            f"                {rb}]\n"
            f"            {rb},\n"
            f"            options: {lb}\n"
            "                responsive: false,\n"
            "                maintainAspectRatio: false,\n"
            f"                layout: {lb} padding: 3 {rb},\n"
            f"                animation: {lb} duration: 0 {rb},\n"
            f"                scales: {lb}\n"
            f"                    r: {lb}\n"
            "                        beginAtZero: true,\n"
            "                        max: 100,\n"
            f"                        ticks: {lb} stepSize: 20 {rb},\n"
            f"                        pointLabels: {lb}\n"
            f"                            font: {lb} size: 14 {rb},\n"
            "                            padding: 8\n"
            f"                        {rb}\n"
            f"                    {rb}\n"
            f"                {rb},\n"
            f"                plugins: {lb} legend: {lb} position: 'top'{rb} {rb}\n"
            f"            {rb}\n"
            f"        {rb});\n"
        )

    comparison_radar_dataset = primary_dataset + secondary_dataset

    html = f"""<!DOCTYPE html>
<html lang=\"ko\">
<head>
    <meta charset=\"UTF-8\"/>
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"/>
    <title>CommuniLab 통역가 추천 보고서</title>
    <script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
    <style>
        body {lb}
            font-family: 'Noto Sans KR', sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            background-color: #f5f5f5;
        {rb}
        .container {lb}
            width: min(100%, 96vw);
            margin: 0 auto;
            background: white;
            padding: clamp(24px, 4vw, 64px);
            border-radius: 16px;
            box-shadow: 0 6px 30px rgba(15, 23, 42, 0.12);
            box-sizing: border-box;
        {rb}
        .header {lb}
            text-align: center;
            border-bottom: 3px solid #01135d;
            padding-bottom: 20px;
            margin-bottom: 30px;
        {rb}
        .header h1 {lb}
            color: #01135d;
            margin: 0;
            font-size: 2.2em;
        {rb}
        .header .subtitle {lb}
            color: #7f8c8d;
            font-size: 1.1em;
            margin-top: 10px;
        {rb}
        .header .meta {lb}
            color: #94a3b8;
            font-size: 0.95em;
            margin-top: 6px;
        {rb}
        .section {lb}
            margin-bottom: 30px;
        {rb}
        .section-title {lb}
            background: #34495e;
            color: white;
            padding: 10px 20px;
            margin: 20px 0 15px 0;
            border-radius: 5px;
            font-weight: bold;
            font-size: 1.2em;
        {rb}
        .primary-section {lb} background: #01135D; {rb}
        .secondary-section {lb} background: #2c3e50; {rb}
        .llm-content {lb}
            background: #f8fafc;
            border-radius: 12px;
            padding: 16px;
            border: 1px solid #e2e8f0;
            color: #1f2937;
            margin-bottom: 20px;
        {rb}
        .metric-desc {lb}
            list-style: none;
            padding: 0;
            margin: 0;
            display: flex;
            flex-direction: column;
            gap: 13px;
        {rb}
        .metric-desc li {lb}
            background: #eef2ff;
            border-radius: 10px;
            padding: 12px;
            color: #1f2937;
            font-size: 0.95em;
        {rb}
        .metric-desc strong {lb}
            display: block;
            color: #1d4ed8;
            margin-bottom: 6px;
        {rb}
        .comparison-table {lb}
            width: 100%;
            border-collapse: collapse;
        {rb}
        .comparison-table th, .comparison-table td {lb}
            border: 1px solid #e2e8f0;
            padding: 12px 14px;
            text-align: center;
            height: 60px;
        {rb}
        .comparison-table th {lb}
            background: #f8fafc;
            font-weight: 600;
        {rb}
        .recommendation-header {lb}
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 16px;
        {rb}
        .rank-badge {lb}
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: #01135D;
            color: white;
            font-weight: 700;
        {rb}
        .rank-badge.secondary {lb}
            background: #F4BA1A;
            color: #1f2937;
        {rb}
        .recommendation-title {lb}
            font-size: 1.4em;
            margin: 0;
            color: #1f2937;
        {rb}
        .recommendation-title.secondary {lb}
            color: #2d3748;
        {rb}
        .chart-container, .flex-container, .comparison-wrapper {lb}
            display: flex;
            gap: 24px;
            flex-wrap: wrap;
        {rb}
        .comparison-column {lb}
            flex: 1 1 320px;
            min-width: 280px;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 16px;
        {rb}
        .comparison-column.desc-column {lb}
            display: flex;
            flex-direction: column;
            gap: 12px;
        {rb}
        .chart-title {lb}
            font-size: 1.05em;
            font-weight: 600;
            margin-bottom: 12px;
            color: #1f2937;
        {rb}
        .comparison-column.chart-column {lb}
            flex: 2 1 600px;
            min-width: 480px;
            min-height: 480px;
            display: flex;
            align-items: center;
            justify-content: center;
        {rb}
        .comparison-column.table-column {lb}
            flex: 1 1 360px;
            min-width: 320px;
        {rb}
        .comparison-column.chart-column canvas {lb}
            width: 500px !important;
            height: 500px !important;
        {rb}
        .comparison-column.chart-column.evaluation-chart {lb}
            flex: 1 1 420px;
            min-width: 320px;
            min-height: 320px;
        {rb}
        .comparison-column.table-column.evaluation-table {lb}
            flex: 1 1 320px;
            min-width: 280px;
        {rb}
        .radar-wrapper {lb}
            background: #f8fafc;
            border-radius: 14px;
            padding: 16px;
            border: none;
            width: 100%;
            min-width: 320px;
            max-width: 500px;
            min-height: 320px;
            max-height: 500px;
            margin: 0 auto;
            position: relative;
            display: flex;
            align-items: center;
            justify-content: center;
        {rb}
        .radar-wrapper canvas {lb}
            width: 100% !important;
            height: 100% !important;
            max-width: 500px;
            max-height: 500px;
        {rb}
        .comparison-column.chart-column.evaluation-chart .radar-wrapper {lb}
            max-width: 420px;
            max-height: 420px;
            min-width: 320px;
            min-height: 320px;
        {rb}
        .score-table {lb}
            width: 100%;
            border-collapse: collapse;
        {rb}
        .score-table th, .score-table td {lb}
            border: 1px solid #e2e8f0;
            padding: 12px 14px;
            text-align: center;
        {rb}
        .score-table th {lb}
            background: #f8fafc;
            font-weight: 600;
        {rb}
        .score-cell {lb}
            text-align: center;
            font-weight: 600;
        {rb}
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <h1>CommuniLab 통역가 추천 보고서</h1>
            <p class=\"subtitle\">{subtitle}</p>
        </div>

        <div class=\"section\">
            <div class=\"section-title\">개요</div>
            <div class=\"llm-content\">{overview_html}</div>
        </div>

        <div class=\"section\">
            <div class=\"section-title\">통역사 역량 비교 분석</div>
            <div class=\"comparison-wrapper\">
                <div class=\"comparison-column chart-column\">
                    <canvas id=\"comparisonSkillsRadarChart\"></canvas>
                </div>
                <div class=\"comparison-column table-column\">
                    {comparison_table_html}
                </div>
                <div class=\"comparison-column desc-column\">
                    {metric_description_html}
                </div>
            </div>
        </div>

        <div class=\"section\">
            <div class=\"section-title primary-section\">1순위 통역사 평가</div>
            <div class=\"recommendation-header\">
                <span class=\"rank-badge\">1</span>
                <h2 class=\"recommendation-title\">{escape(primary['name'])} 평가</h2>
            </div>
            <div class=\"llm-content\">{primary['sections_html']}</div>
            <div class=\"comparison-wrapper\">
                <div class=\"comparison-column chart-column evaluation-chart\">
                    <div class=\"chart-title\">{escape(primary['name'])} 전문 역량 평가</div>
                    <div class=\"radar-wrapper\">
                        <canvas id=\"primarySkillsRadarChart\"></canvas>
                    </div>
                </div>
                <div class=\"comparison-column table-column evaluation-table\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr><th>평가 항목</th><th>점수</th></tr>
                        {primary['score_rows_html']}
                    </table>
                </div>
            </div>
        </div>

        {secondary_chart_section}
    </div>

    <script>
        const comparisonSkillsCtx = document.getElementById('comparisonSkillsRadarChart').getContext('2d');
        new Chart(comparisonSkillsCtx, {lb}
            type: 'radar',
            data: {lb}
                labels: {metric_labels_js},
                datasets: [{comparison_radar_dataset}]
            {rb},
            options: {lb}
                responsive: false,
                maintainAspectRatio: false,
                layout: {lb} padding: 3 {rb},
                animation: {lb} duration: 0 {rb},
                scales: {lb}
                    r: {lb}
                        beginAtZero: true,
                        max: 100,
                        ticks: {lb} stepSize: 20 {rb},
                        pointLabels: {lb}
                            font: {lb}
                                size: 14
                            {rb},
                            padding: 8
                        {rb}
                    {rb}
                {rb},
                plugins: {lb} legend: {lb} position: 'top'{rb} {rb}
            {rb}
        {rb});

        const primarySkillsCtx = document.getElementById('primarySkillsRadarChart').getContext('2d');
        new Chart(primarySkillsCtx, {lb}
            type: 'radar',
            data: {lb}
                labels: {metric_labels_js},
                datasets: [{lb}
                    label: '{escape(primary['name'])} (1순위)',
                    data: [{primary_radar_values}],
                    backgroundColor: 'rgba(85, 132, 255, 0.22)',
                    borderColor: '#5584FF',
                    borderWidth: 2,
                    pointBackgroundColor: '#5584FF',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#5584FF'
                {rb}]
            {rb},
            options: {lb}
                responsive: false,
                maintainAspectRatio: false,
                layout: {lb} padding: 3 {rb},
                animation: {lb} duration: 0 {rb},
                scales: {lb}
                    r: {lb}
                        beginAtZero: true,
                        max: 100,
                        ticks: {lb} stepSize: 20 {rb},
                        pointLabels: {lb}
                            font: {lb}
                                size: 14
                            {rb},
                            padding: 8
                        {rb}
                    {rb}
                {rb},
                plugins: {lb} legend: {lb} position: 'top'{rb} {rb}
            {rb}
        {rb});

        {secondary_radar_dataset}
    </script>
</body>
</html>
"""
    return html


def main() -> None:
    raw_input = sys.stdin.read()
    try:
        payload = json.loads(raw_input or "{}")
    except json.JSONDecodeError:
        print(json.dumps({"error": "Invalid JSON"}, ensure_ascii=False))
        return

    project = payload.get("project") or {}
    interpreters = payload.get("interpreters") or []
    if not interpreters:
        fallback_html = (
            "<!DOCTYPE html><html lang=\"ko\"><head><meta charset=\"UTF-8\"/>"
            "<title>추천 보고서</title></head><body><h1>추천 결과가 없습니다.</h1></body></html>"
        )
        print(json.dumps({"html": fallback_html, "placeholders": {}}, ensure_ascii=False))
        return

    priority_items = _ensure_list(project.get("priorities"))
    metric_order = _resolve_metric_order(priority_items)

    max_entries = min(len(interpreters), 2)
    entries: List[Optional[Dict[str, Any]]] = [None] * max_entries

    with ThreadPoolExecutor(max_workers=max_entries + 1) as executor:
        future_to_index = {
            executor.submit(_build_interpreter_entry, interpreters[index], project, metric_order): index
            for index in range(max_entries)
        }
        overview_future = executor.submit(_generate_comprehensive_overview, project, interpreters[:2]) if max_entries >= 2 else None

        for future in as_completed(future_to_index):
            index = future_to_index[future]
            entries[index] = future.result()

        comprehensive_overview_text = overview_future.result() if overview_future else None

    entries = [entry for entry in entries if entry]

    # Enforce rank consistency: 1순위 점수 >= 2순위 점수
    if len(entries) >= 2:
        primary = entries[0]
        secondary = entries[1]

        # Check each metric and adjust if needed
        for metric in ["expertise", "accuracy", "experience", "reliability", "targetFit", "overall"]:
            if secondary["score_dict"][metric] > primary["score_dict"][metric]:
                # Cap secondary score to primary score
                secondary["score_dict"][metric] = primary["score_dict"][metric]
                print(f"[Report] 순위 역전 방지: {metric} 점수 조정 ({secondary['name']} → {primary['score_dict'][metric]}점)", file=sys.stderr)

        # Update secondary chart values and score rows
        secondary["chart_values"] = [secondary["score_dict"][m] for m in metric_order]
        secondary["score_rows_html"] = _build_score_rows(secondary["score_dict"], metric_order)

    if comprehensive_overview_text:
        overview_text_plain = comprehensive_overview_text.strip()
        overview_html = _html_from_lines(comprehensive_overview_text)
    else:
        primary_name = entries[0]["name"] if entries else "통역사"
        secondary_name = entries[1]["name"] if len(entries) > 1 else "후보"
        default_overview_lines = [
            "본 보고서는 프로젝트 요구사항에 최적화된 통역사 2명을 추천합니다.",
            f"1순위 {primary_name}과 2순위 {secondary_name}를 선정했습니다.",
            "각 후보의 역량을 5가지 평가 항목으로 분석하고 레이더 차트로 비교했습니다."
        ]
        overview_text_plain = "\n".join(default_overview_lines)
        overview_html = _html_from_lines(overview_text_plain)

    html = _render_html(project, entries, metric_order, overview_html)

    primary_entry = entries[0] if entries else None
    secondary_entry = entries[1] if len(entries) > 1 else None

    def _score_to_str(value: Any) -> str:
        if value is None:
            return "-"
        if isinstance(value, (int, float)):
            return str(int(round(value)))
        return str(value)

    comparison_lines: List[str] = []
    if primary_entry and primary_entry.get("summary_fragments"):
        comparison_lines.append(
            f"{primary_entry['name']}: " + "; ".join(primary_entry["summary_fragments"])
        )
    if secondary_entry and secondary_entry.get("summary_fragments"):
        comparison_lines.append(
            f"{secondary_entry['name']}: " + "; ".join(secondary_entry["summary_fragments"])
        )
    comparison_summary_plain = "\n".join(comparison_lines)

    metric_explanation_plain = "\n".join(
        f"{METRIC_LABELS[key]}: {METRIC_DESCRIPTIONS[key]}"
        for key in metric_order
    )

    attribute_placeholder_map = [
        ("expertise", "expertise"),
        ("accuracy", "accuracy"),
        ("experience", "experience"),
        ("reliability", "reliability"),
        ("target_fit", "targetFit"),
        ("overall", "overall"),
    ]

    project_title = project.get("eventType") or project.get("projectName") or "CommuniLab 추천 프로젝트"
    project_date = project.get("eventDate") or datetime.utcnow().strftime("%Y-%m-%d")

    docx_placeholders = {
        "{{project_title}}": project_title,
        "{{project_date}}": project_date,
        "{{overview_text}}": overview_text_plain,
        "{{comparison_summary}}": comparison_summary_plain,
        "{{metric_explanation}}": metric_explanation_plain,
        "{{primary.name}}": primary_entry["name"] if primary_entry else "선정되지 않음",
        "{{secondary.name}}": secondary_entry["name"] if secondary_entry else "선정되지 않음",
        "{{primary.evaluation_text}}": (primary_entry.get("evaluation_text") if primary_entry else "") or "",
        "{{secondary.evaluation_text}}": (secondary_entry.get("evaluation_text") if secondary_entry else "") or "",
    }

    primary_scores = primary_entry["score_dict"] if primary_entry else {}
    secondary_scores = secondary_entry["score_dict"] if secondary_entry else {}

    for placeholder, score_key in attribute_placeholder_map:
        docx_placeholders[f"{{{{primary.attribute_scores.{placeholder}}}}}"] = _score_to_str(primary_scores.get(score_key))
        docx_placeholders[f"{{{{secondary.attribute_scores.{placeholder}}}}}"] = _score_to_str(secondary_scores.get(score_key))

    output_payload = {
        "html": html,
        "placeholders": docx_placeholders
    }
    print(json.dumps(output_payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
