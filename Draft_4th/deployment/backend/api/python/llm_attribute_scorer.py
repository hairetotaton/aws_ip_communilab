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

import os
from pathlib import Path

# Determine the base path for prompts relative to the current file
PROMPT_DIR = Path(__file__).parent.parent / "prompts"

def _load_prompt_template(filename: str) -> str:
    """Loads a prompt template from the prompts directory."""
    filepath = PROMPT_DIR / filename
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()

INSTRUCTION_PREFIX = _load_prompt_template("attribute_scorer_instruction.md")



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
