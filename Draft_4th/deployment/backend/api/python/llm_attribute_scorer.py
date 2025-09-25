#!/usr/bin/env python3
"""LLM-based attribute scoring for interpreter recommendations."""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict

import boto3

MODEL_ID = os.getenv("BEDROCK_SCORER_MODEL_ID", os.getenv("BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"))
REGION = os.getenv("BEDROCK_REGION", "us-east-1")
MAX_TOKENS = int(os.getenv("LLM_SCORER_MAX_TOKENS", "20000"))
TEMPERATURE = float(os.getenv("LLM_SCORER_TEMPERATURE", "0"))
TOP_P = float(os.getenv("LLM_SCORER_TOP_P", "0.9"))

bedrock = boto3.client("bedrock-runtime", region_name=REGION)

INSTRUCTION_PREFIX = """당신은 CommuniLab의 통역사 추천 평가 관리자입니다. 주어진 프로젝트 요구사항과 통역사 프로필을 분석하여 다섯 가지 역량 점수와 관련 설명을 산출하세요. 모든 점수는 0부터 100 사이 실수(소수 둘째 자리)로 제공해야 합니다. JSON에 포함된 구조화 데이터(예: work_experience_years, industry_coverage, flags, required_flags 등)를 반드시 활용하세요.

[평가 항목]
1. 전문성(Expertise): 학력, 자격증, 전문 지식, 고난도 프로젝트 수행 이력.
2. 경력(Experience): 총 경력 기간, 프로젝트 수와 규모, 최신 프로젝트 활동. 최신성을 반드시 반영하세요.
3. 신뢰성(Reliability): 고객/내부 평가, 재지명 이력, 부정적 피드백 여부.
4. 정확성(Accuracy): 통역 품질, 전문 용어 사용 적절성, 현장 대응 능력.
5. 타깃업계 적합성(Target Industry Fit): 요구 산업 분야와 동일/유사 업계 경험, 반복 프로젝트 여부.

[최신성 감쇠 지침]
- reference_year와 tau가 제공됩니다.
- 통역사 텍스트에서 가장 최근 활동 연도를 추출하고, 필요 시 월도 참조하세요.
- 연도가 없으면 decay_factor=1로 간주합니다.
- 감쇠 공식: decay_factor = exp(-(reference_year - latest_year) / tau).
- experience_score는 decay_factor가 적용된 최종 값이어야 합니다.
- latest_activity_year가 불명확하면 null로 두고 decay_factor=1을 유지하세요.

[최종 점수]
- attribute_weights(전문성/정확성/경력/신뢰성/타깃업계 적합성)과 similarity_weight가 제공됩니다.
- similarity_score는 입력으로 주어지는 값을 사용합니다.
- final_overall_score = Σ(attribute_weight_k × attribute_score_k) + similarity_weight × similarity_score.
- similarity_score 역시 0~100 범위 값을 그대로 사용합니다.

[출력 형식]
JSON만 출력하세요. 형식 예시는 다음과 같습니다.
{
  "expertise_score": number,
  "experience_score": number,
  "reliability_score": number,
  "accuracy_score": number,
  "target_industry_fit_score": number,
  "latest_activity_year": number | null,
  "decay_factor": number,
  "similarity_score": number,
 "final_overall_score": number,
 "explanations": {
    "expertise": "...",
    "experience": "...",
    "reliability": "...",
    "accuracy": "...",
    "target_industry_fit": "...",
    "overall": "..."
  }
}

- explanations 항목은 각 점수의 근거를 1~2문장으로 요약합니다.
- 정보가 부족하면 "정보 부족"이라고 명시하세요.
- 부가 설명이나 해설 없이 JSON만 반환하세요.
 - interpreter_profile.flags는 전문성 여부(예: 의료/법무/반도체/국방/정상회담/IT in-house)를 나타냅니다. required_flags가 비어있지 않다면 해당 조건을 충족했는지 평가에 반영하세요.
 - industry_coverage.details에는 각 산업별 project_count가 포함됩니다. 산업 적합성과 경력 점수를 산정할 때 평균 프로젝트 수와 coverageRatio를 참고하세요.
 - work_experience_years는 실제 연차입니다. 경력 점수에서 반드시 고려하세요.
 - profile_summary에는 work, certification, 기타 요약이 분리되어 있으니 관련 근거를 활용하세요.
"""


def _invoke_llm(prompt: str) -> str:
    body = json.dumps(
        {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURE,
            "top_p": TOP_P,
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
    content = payload.get("content") or []
    if not content:
        return ""
    return content[0].get("text", "").strip()


def _build_prompt(project: Dict[str, Any], interpreter: Dict[str, Any]) -> str:
    payload = {
        "project_requirements": {
            "event_type": project.get("eventType"),
            "industries": project.get("industries", []),
            "languages": project.get("languages", []),
            "interpretation_types": project.get("interpretationTypes", []),
            "priorities": project.get("priorities", []),
            "attribute_weights": project.get("attributeWeights", {}),
            "similarity_weight": project.get("similarityWeight"),
            "additional_requests": project.get("additionalRequests"),
            "project_description": project.get("projectDescription"),
            "reference_year": project.get("referenceYear"),
            "tau": project.get("tau")
        },
        "interpreter_profile": {
            "talent_id": interpreter.get("talentId"),
            "name": interpreter.get("name"),
            "matched_languages": interpreter.get("languages", []),
            "matched_interpretation_types": interpreter.get("interpretationTypes", []),
            "matched_industries": interpreter.get("industryMatches", []),
            "primary_specializations": interpreter.get("primarySpecializations", []),
            "client_feedback_rating": interpreter.get("clientFeedbackRating"),
            "comlab_feedback_rating": interpreter.get("comlabFeedbackRating"),
            "profile_summary": interpreter.get("profileSummary"),
            "flags": interpreter.get("flags", {}),
            "work_experience_years": interpreter.get("workExperienceYears"),
            "industry_coverage": interpreter.get("industryCoverage", {}),
            "industry_score_hint": interpreter.get("industryScore"),
            "industry_project_score_hint": interpreter.get("industryProjectScore"),
            "required_flags": interpreter.get("requiredFlags", []),
            "similarity_score": interpreter.get("similarityScore"),
            "rating_score_hint": interpreter.get("ratingScoreApprox")
        }
    }

    return f"{INSTRUCTION_PREFIX}\n\n[입력 데이터]\n{json.dumps(payload, ensure_ascii=False, indent=2)}"


def _extract_json(text: str) -> Dict[str, Any]:
    if not text:
        return {}
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start = text.find('{')
    end = text.rfind('}')
    if start == -1 or end == -1 or end <= start:
        return {}
    snippet = text[start:end + 1]
    try:
        return json.loads(snippet)
    except json.JSONDecodeError:
        return {}


def _score_one(project: Dict[str, Any], interpreter: Dict[str, Any]) -> Dict[str, Any]:
    prompt = _build_prompt(project, interpreter)
    try:
        response_text = _invoke_llm(prompt)
    except Exception as error:  # noqa: BLE001
        print(f"[LLM Attribute Scorer] invocation error: {error}", file=sys.stderr)
        return {
            "talentId": interpreter.get('talentId'),
            "scores": {},
            "explanations": {},
            "decay_factor": None,
            "final_overall_score": None,
            "latest_activity_year": None
        }

    parsed = _extract_json(response_text)
    return {
        "talentId": interpreter.get('talentId'),
        "scores": {
            "expertise_score": parsed.get('expertise_score'),
            "experience_score": parsed.get('experience_score'),
            "reliability_score": parsed.get('reliability_score'),
            "accuracy_score": parsed.get('accuracy_score'),
            "target_industry_fit_score": parsed.get('target_industry_fit_score')
        },
        "decay_factor": parsed.get('decay_factor'),
        "final_overall_score": parsed.get('final_overall_score'),
        "latest_activity_year": parsed.get('latest_activity_year'),
        "similarity_score": parsed.get('similarity_score'),
        "explanations": parsed.get('explanations', {})
    }


def main() -> None:
    raw_input = sys.stdin.read()
    try:
        payload = json.loads(raw_input or '{}')
    except json.JSONDecodeError:
        print(json.dumps({"results": []}, ensure_ascii=False))
        return

    project = payload.get('project') or {}
    interpreters = payload.get('interpreters') or []

    results = []
    with ThreadPoolExecutor(max_workers=min(len(interpreters), 5)) as executor:
        future_to_interpreter = {
            executor.submit(_score_one, project, interpreter): interpreter
            for interpreter in interpreters
        }

        for future in as_completed(future_to_interpreter):
            result = future.result()
            results.append(result)

    # Keep the order consistent with input
    talent_order = {interpreter.get('talentId'): index for index, interpreter in enumerate(interpreters)}
    results.sort(key=lambda item: talent_order.get(item.get('talentId'), 0))

    print(json.dumps({"results": results}, ensure_ascii=False))


if __name__ == '__main__':
    main()
