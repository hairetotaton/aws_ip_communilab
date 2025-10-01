# 통역사 추천 점수 산출 및 보고서 생성 흐름

아래 단계들은 추천 점수가 어떻게 계산되고 보고서로 연결되는지 보여줍니다. 각 단계에 핵심 코드와 파일 위치 주석을 함께 정리했습니다.

## 1. 프로젝트 입력 정규화∙후보 필터링

```javascript
const normalizedLanguages = toNormalizedArray(languages);
const requiredFlags = extractRequiredFlags(additionalRequests);
if (requiredFlags.length > 0) {
  const flagFiltered = interpreterProfiles.filter((interpreter) => meetsFlagRequirements(interpreter, requiredFlags));
  if (flagFiltered.length > 0) { candidates = flagFiltered; }
}
if (normalizedIndustries.length > 0) {
  let filteredCandidates = [];
  for (let required = normalizedIndustries.length; required >= 1; required -= 1) {
    const subset = candidates.filter((interpreter) => {
      const coverage = evaluateIndustryCoverage(interpreter, normalizedIndustries);
      return coverage.coveredCount >= required;
    });
    if (subset.length > 0) { filteredCandidates = subset; break; }
  }
  if (filteredCandidates.length > 0) { candidates = filteredCandidates; }
}
```
- 파일: `deployment/backend/api/src/services/recommendationService.js:529-586`
- 역할: 추가 요청에서 추출한 전문성 플래그, 산업·언어·통역 유형 조건으로 후보를 좁힙니다.

## 2. 후보별 내부 점수 산출

```javascript
const faissScore = faissScores[interpreter.talentId];
const fallbackSimilarity = cosineSimilarity(interpreter.freq, queryFreq);
const similarityUnit = Number.isFinite(faissScore)
  ? Math.min(Math.max(faissScore, 0), 1)
  : Math.min(Math.max(fallbackSimilarity, 0), 1);
const similarityScore = similarityUnit * 100;

const normalizedYears = interpreter.workExperienceYears
  ? Math.min(interpreter.workExperienceYears / 10, 1)
  : 0;
const normalizedProjects = avgProjects > 0 ? Math.min(avgProjects / 5, 1) : 0;
const experienceScoreNormalized = (normalizedYears + normalizedProjects) / 2;

const clientRatingScore = ratingToScore(interpreter.clientFeedbackRating);
const comlabRatingScore = ratingToScore(interpreter.comlabFeedbackRating);
const ratingScoreNormalized = (clientRatingScore + comlabRatingScore) / 2;
```
- 파일: `deployment/backend/api/src/services/recommendationService.js:603-655`
- 역할: FAISS 유사도(없을 경우 TF 코사인), 산업 커버리지, 연차, 프로젝트 수, 고객/내부 평점을 0~1 혹은 0~100 범위로 정규화합니다.

## 3. LLM을 통한 역량 점수 보정

```javascript
const interpreterPayloads = llmTargets.map((item) => ({
  talentId: item.interpreter.talentId,
  workExperienceYears: item.interpreter.workExperienceYears || 0,
  industryCoverage: item.industryCoverage,
  similarityScore: Number(item.similarityScore.toFixed(4)),
  ratingScoreApprox: Number((item.ratingScoreNormalized * 100).toFixed(2))
}));
const llmScores = await runLlmAttributeScoring(projectPayload, interpreterPayloads);

const attributeScores = {
  expertise: clampScore(llmScoresObj.expertise_score, fallbackAttributeScores.expertise),
  experience: clampScore(llmScoresObj.experience_score, fallbackAttributeScores.experience),
  reliability: clampScore(llmScoresObj.reliability_score, fallbackAttributeScores.reliability),
  accuracy: clampScore(llmScoresObj.accuracy_score, fallbackAttributeScores.accuracy),
  targetFit: clampScore(llmScoresObj.target_industry_fit_score, fallbackAttributeScores.targetFit)
};
```
- 파일: `deployment/backend/api/src/services/recommendationService.js:680-753`
- 역할: AWS Bedrock Claude가 산출한 다섯 역량 점수를 사용하되, 값이 없거나 범위를 벗어나면 내부 휴리스틱 점수로 대체합니다.

## 4. 우선순위 가중 합산 및 최종 점수 산출

```javascript
const weightedAttributeSum = Object.entries(attributeScores).reduce((sum, [key, value]) => (
  sum + (attributeWeights[key] || 1) * value
), 0);
const rawScore = weightedAttributeSum + (SIMILARITY_BASE_WEIGHT * item.similarityScore);

const maxRawScore = scoredCandidates.reduce((max, candidate) => Math.max(max, candidate.rawScore), 0);
const normalizedCandidates = scoredCandidates.map((candidate) => ({
  ...candidate,
  score: Number(((candidate.rawScore / maxRawScore) * 100).toFixed(4))
}));
```
- 파일: `deployment/backend/api/src/services/recommendationService.js:755-836`
- 역할: 고객 우선순위에서 도출한 가중치로 역량 점수를 합산하고, 기본 유사도 가중치(`SIMILARITY_BASE_WEIGHT`)와 결합하여 rawScore를 계산한 뒤 상대 정규화합니다.

### 4-1. 점수 공식 및 감쇠 상수 반영

- 최종 원시 점수 식
  
  `rawScore = Σ (attributeWeights[k] × attributeScores[k]) + SIMILARITY_BASE_WEIGHT × similarityScore`
  
  - `attributeWeights[k]`는 우선순위 배열 순서에 따라 `{ base: 1, ranks: [3, 2.5, 2, 1.5, 1.2] }`에서 선택됩니다 (`deployment/backend/api/src/services/recommendationService.js:236`).
  - `similarityScore`는 FAISS/코사인 결과(0~1)를 100배 확장한 값입니다.

- 감쇠 상수(`tau`) 전달 및 경험 점수 반영
  ```javascript
  const projectPayload = {
    ...,
    referenceYear,
    tau: RECENCY_DECAY_TAU
  };
  ```
  - 파일: `deployment/backend/api/src/services/recommendationService.js:707-718`
  - 역할: Claude가 `decay_factor = exp(-(referenceYear - latest_year) / tau)` 공식을 적용해 경험 점수를 최신성에 따라 조정하도록 지시합니다 (`deployment/backend/api/python/llm_attribute_scorer.py:22-74`).

- LLM 응답에 포함된 감쇠 결과 저장
  ```javascript
  const decayFactor = Number(llmResult.decay_factor);
  ...
  experienceRecencyDecay: Number.isFinite(decayFactor) ? Number(decayFactor.toFixed(4)) : 1,
  ```
  - 파일: `deployment/backend/api/src/services/recommendationService.js:724-806`
  - 역할: LLM이 반환한 감쇠 계수를 보조 정보로 보관하며, 보고서와 로그에서 최신성 반영 정도를 확인할 수 있습니다.

## 5. Node → Python 보고서 입력 구성

```javascript
const interpretersForReport = (result.recommendations || []).map((item, index) => ({
  rank: index + 1,
  name: item.name,
  talentId: item.talentId,
  scores: {
    score: item.score,
    industryScore: item.industryScore,
    similarityScore: item.similarityScore,
    experienceScore: item.experienceScore,
    ratingScore: item.ratingScore
  },
  priorityBreakdown: item.priorityBreakdown || {},
  matchedIndustries: item.matchedIndustries || [],
  matchedLanguages: item.matchedLanguages || [],
  matchedInterpretationTypes: item.matchedInterpretationTypes || [],
  reasons: item.reasons || [],
  clientFeedbackText: item.profile?.clientFeedbackText,
  comlabFeedbackText: item.profile?.comlabFeedbackText
}));
const reportHtml = await generateReport({ eventType, industries, languages, priorities, additionalRequests, requiredPeople }, interpretersForReport);
```
- 파일: `deployment/backend/api/src/routes/recommendations.js:148-185`
- 역할: 상위 추천 2명을 보고서 생성기로 전달할 구조체로 변환하고, Python 스크립트를 실행합니다.

## 6. Python 보고서 스크립트 – 점수 처리

```python
score_dict = _scores_to_dict({
    "expertise": interpreter.scores.get("industryScore", 0.6),
    "accuracy": interpreter.scores.get("similarityScore", 0.6),
    "experience": interpreter.scores.get("experienceScore", 0.6),
    "reliability": interpreter.scores.get("ratingScore", 0.6),
    "targetFit": interpreter.scores.get("industryScore", 0.6),
    "overall": interpreter.scores.get("score", 0.7),
})
vector_summary = _build_vector_summary(interpreter, project_text, project_vector)

prompt = _build_prompt(
    interpreter,
    project,
    interpreter.rank == 1,
    vector_summary,
)
```
- 파일: `deployment/backend/api/python/report_generator.py:340-358`
- 역할: Node에서 전달된 점수를 0~1 범위로 나눴다가 0~100 정수로 변환하고, 임베딩 기반 하이라이트를 포함한 Claude 프롬프트를 구성합니다.

## 7. Claude 보고서 응답 파싱 및 최종 문장 생성

```python
llm_raw = _invoke_claude(prompt)
llm_response = json.loads(llm_raw)
semantic_score = int(round(max(0.0, min(1.0, vector_summary.get("semanticScore", 0.0))) * 100))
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
```
- 파일: `deployment/backend/api/python/report_generator.py:360-412`
- 역할: Claude가 작성한 overview/섹션/점수를 채택하고, 임베딩 유사도 점수를 더해 보고서 엔트리를 구성합니다.

## 8. 최종 HTML 렌더링

```python
def _render_html(report_bundle: Dict[str, Any]) -> str:
    project = report_bundle.get("project", {})
    reports = report_bundle.get("reports", [])
    if not reports:
        return "<!DOCTYPE html><html lang=\"ko\"><head><meta charset=\"UTF-8\" /><title>추천 보고서</title></head><body><h1>추천 결과가 없습니다.</h1></body></html>"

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
    ...
```
- 파일: `deployment/backend/api/python/report_generator.py:423-520`
- 역할: LLM 결과와 점수 데이터를 바탕으로 HTML 템플릿(Chart.js 포함)을 완성합니다.

---

이 문서는 통역사 추천 점수 처리 흐름과 최종 보고서 생성 과정을 단계별 코드와 함께 요약한 자료입니다.
