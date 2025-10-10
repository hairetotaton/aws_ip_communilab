# 통역가 추천 점수 산출 및 보고서 생성 과정 분석

## 1. 전체 프로세스 개요

통역가 추천 과정은 요청 접수부터 최종 보고서 생성까지 총 5단계의 파이프라인으로 구성됩니다. Node.js 기반의 백엔드 서비스가 전체 과정을 조율하며, 각 단계의 핵심적인 AI 연산(유사도 검색, 점수 산출, 텍스트 생성)은 별도의 파이썬 스크립트를 호출하여 수행합니다.

```mermaid
graph TD
    A[API 요청 접수<br>(POST /recommendations)] --> B{1. 후보군 필터링<br>(Node.js)};
    B --> C{2. 유사도 랭킹<br>(faiss_ranker.py)};
    C --> D{3. LLM 속성 점수화<br>(llm_attribute_scorer.py)};
    D --> E{4. 최종 점수 계산<br>(Node.js)};
    E --> F{5. 보고서 생성<br>(report_generator.py)};
    F --> G[HTML 보고서 반환<br>(GET /:jobId)];
```

---

## 2. 단계별 상세 분석

### 1단계: 후보군 필터링 (`recommendationService.js`)

API를 통해 프로젝트 요구사항(언어, 산업, 통역 유형, 상세 설명 등)이 접수되면, 백엔드 서비스는 가장 먼저 기본 자격 조건을 만족하는 통역가를 선별합니다.

- **Hard Filters:** 전체 통역사 목록(`interpreters.json`)에서 아래 조건들을 **모두** 만족하는 후보만 1차적으로 선별합니다.
    1.  **요구 언어 부합:** 요청된 언어 중 하나 이상 구사 가능한 통역사
    2.  **요구 산업 경험:** 요청된 산업 분야 경험이 있는 통역사
    3.  **요구 통역 유형 경험:** 요청된 통역 유형 경험이 있는 통역사
    4.  **특별 요구사항 충족:** 프로젝트 상세 설명에 포함된 특정 키워드(예: '법률', '반도체', '정상회의')에 해당하는 전문성 플래그(`hasLegalExperience` 등)를 보유한 통역사

이 단계를 통과한 통역가들만이 다음 단계의 점수 산출 대상이 됩니다.

### 2단계: 유사도 랭킹 (`faiss_ranker.py`)

1단계에서 필터링된 후보들을 대상으로, 프로젝트 내용과 가장 관련성이 높은 통역가를 찾는 과정입니다.

- **실행:** `recommendationService.js`가 `faiss_ranker.py` 파이썬 스크립트를 `spawn`을 통해 실행합니다.
- **입력:**
    - `query_text`: 프로젝트의 상세 설명 및 우선순위 텍스트
    - `candidate_ids`: 1단계를 통과한 후보 통역가들의 ID 목록
- **프로세스:**
    1.  **쿼리 임베딩:** `query_text`를 Ollama 임베딩 모델(`bge-m3`)을 사용해 고차원 벡터로 변환합니다.
    2.  **FAISS 검색:** 미리 구축된 통역사 프로필 FAISS 인덱스 내에서, 입력된 쿼리 벡터와 가장 가까운(유사도가 높은) 통역사 벡터를 검색합니다. 이 때, 검색 범위를 `candidate_ids` 목록으로 제한하여 관련 없는 통역사는 제외합니다.
    3.  **유사도 점수(Similarity Score) 반환:** 검색된 벡터와의 거리를 기반으로 0-1 사이의 정규화된 유사도 점수를 계산하여 반환합니다.

### 3단계: LLM 속성 점수화 (`llm_attribute_scorer.py`)

2단계에서 높은 유사도 점수를 받은 상위 후보(최대 5명)에 대해, LLM을 이용한 정밀 평가를 수행합니다.

- **실행:** `recommendationService.js`가 `llm_attribute_scorer.py` 스크립트를 실행합니다.
- **입력:**
    - `project`: 프로젝트 요구사항 (우선순위, 산업 분야 등)
    - `interpreters`: 평가 대상 통역가들의 상세 프로필 (경력 요약, 피드백, 자체 평가 점수 등)
- **프로세스:**
    1.  **프롬프트 생성:** 각 후보 통역가에 대해, 프로젝트 요구사항과 해당 통역사의 프로필 데이터를 조합하여 상세한 평가 프롬프트를 생성합니다.
    2.  **LLM 호출:** AWS Bedrock의 `Claude 3.5 Sonnet` 모델을 호출합니다.
    3.  **5대 역량 평가:** 프롬프트는 LLM에게 아래 5가지 항목에 대해 0-100점 척도로 평가하고, 각 점수에 대한 구체적인 근거를 생성하도록 지시합니다.
        - **전문성 (Expertise)**
        - **경력 (Experience)**
        - **신뢰성 (Reliability)**
        - **정확성 (Accuracy)**
        - **타깃업계 적합성 (Target Industry Fit)**
    4.  **결과 반환:** LLM이 생성한 5대 역량 점수와 평가 근거 텍스트를 JSON 형태로 반환합니다.

### 4단계: 최종 점수 계산 (`recommendationService.js`)

Node.js 서비스는 이전 단계들에서 얻은 모든 점수를 종합하여 최종 순위를 매깁니다.

- **프로세스:**
    1.  **가중치 계산:** 사용자가 선택한 우선순위(예: '전문성' > '경력')에 따라 5대 역량 점수에 대한 가중치를 차등 적용합니다.
    2.  **Raw Score 계산:** 아래 공식에 따라 가중치가 적용된 최종 점수를 합산합니다.
        > `Raw Score` = (`전문성 점수` * `w1`) + (`경력 점수` * `w2`) + ... + (`유사도 점수` * `w_sim`)
    3.  **점수 정규화:** 계산된 `Raw Score` 중 최고점을 100점으로 기준 삼아, 모든 후보의 점수를 0-100 스케일의 최종 점수(`score`)로 변환합니다.
    4.  **순위 정렬:** 최종 점수가 높은 순으로 후보들을 정렬합니다.

### 5단계: 보고서 생성 (`report_generator.py`)

모든 평가와 순위가 완료되면, 최종 상위 2명의 통역사에 대한 보고서를 생성합니다.

- **실행:** `recommendationService.js`가 `report_generator.py` 스크립트를 실행합니다.
- **입력:**
    - `project`: 프로젝트 정보
    - `interpreters`: 최종 선정된 통역가 2명의 모든 데이터 (점수, 순위, 평가 근거 등)
- **프로세스:**
    1.  **서술형 평가 생성 (LLM 호출):** 최종 선정된 2명의 통역사에 대해 각각 LLM(`Claude 3.5 Sonnet`)을 다시 호출합니다. 이번에는 점수 데이터를 기반으로 **"AI 종합 평가", "항목별 상세 분석"** 등 보고서에 들어갈 질적(qualitative)인 텍스트를 생성하도록 요청합니다.
    2.  **HTML 렌더링:** 미리 정의된 HTML 템플릿에 아래 요소들을 삽입하여 최종 보고서를 완성합니다.
        - LLM이 생성한 서술형 평가 내용
        - 최종 점수 및 항목별 점수
        - Chart.js 라이브러리를 활용한 **역량 비교 Radar Chart**
    3.  **HTML 반환:** 완성된 HTML 전체를 문자열로 반환합니다. 이 HTML은 `GET /:jobId` 엔드포인트를 통해 사용자에게 최종적으로 전달됩니다.

---

## 3. 점수 불일치 문제 분석 (로그 vs 보고서)

현재 시스템에는 로그에 출력되는 점수와 최종 HTML 보고서에 표시되는 점수가 서로 다른 문제가 존재합니다.

**핵심 원인: 데이터 전달 누락**

Node.js 백엔드 서비스에서 LLM으로 계산한 상세 속성 점수(`attributeScores`)가 최종 보고서를 생성하는 `report_generator.py` 스크립트로 정상적으로 전달되지 않고 있습니다. 이로 인해 보고서 생성 스크립트는 부정확한 중간 점수들을 기반으로 최종 점수를 **재구성/추정**하게 되고, 이 과정에서 점수 불일치가 발생합니다.

### 문제 발생 흐름

#### 1. '실제 점수' 계산 및 로깅 (`recommendationService.js`)
- `llm_attribute_scorer.py`를 통해 '전문성', '경력' 등 5대 역량에 대한 상세 점수(`attributeScores`)가 정확히 계산됩니다.
- 이 점수들은 `console.log`를 통해 서버 로그에 기록됩니다. 이 로그의 점수가 '실제 점수'입니다.

#### 2. 데이터 누락 발생 (`recommendations.js`)
- `report_generator.py`를 호출하기 직전, 전달할 데이터를 가공하는 과정에서 문제가 발생합니다.
- `recommendInterpreters` 함수로부터 반환된 결과 객체(`item`)에는 `item.attributeScores`가 분명히 존재하지만, 이를 `interpretersForReport` 객체로 변환하면서 해당 필드를 누락시킵니다.

```javascript
// recommendations.js - 데이터 누락이 발생하는 부분
const interpretersForReport = (result.recommendations || []).map((item, index) => ({
  // ...
  scores: { // <-- 문제의 구간
    score: item.score,
    industryScore: item.industryScore,
    similarityScore: item.similarityScore,
    experienceScore: item.experienceScore,
    ratingScore: item.ratingScore
    // *** LLM이 계산한 상세 attributeScores가 여기에 포함되지 않음 ***
  },
  // ...
}));
```

#### 3. '추정 점수' 생성 (`report_generator.py`)
- `report_generator.py`는 상세 점수를 받지 못했기 때문에, 보고서의 Radar Chart를 그리기 위해 어쩔 수 없이 함께 전달된 다른 중간 점수들(`industryScore`, `similarityScore` 등)을 이용해 5대 역량 점수를 임의로 매핑하여 생성합니다.

```python
# report_generator.py - 점수를 재구성/추정하는 부분
score_dict = _scores_to_dict(
    {
        "expertise": interpreter.scores.get("industryScore", 0.6), # 전문성 -> 산업점수? (부정확)
        "accuracy": interpreter.scores.get("similarityScore", 0.6), # 정확성 -> 유사도점수? (부정확)
        "experience": interpreter.scores.get("experienceScore", 0.6),
        "reliability": interpreter.scores.get("ratingScore", 0.6),
        "targetFit": interpreter.scores.get("industryScore", 0.6), # 타깃적합성 -> 산업점수? (부정확)
        "overall": interpreter.scores.get("score", 0.7),
    }
)
```
- 결국, 보고서에는 이 `score_dict`에 기반한 '추정 점수'가 표시되므로 로그의 '실제 점수'와 다르게 됩니다.

### 해결 방안
1.  **`recommendations.js` 수정:** `interpretersForReport` 객체에 `attributeScores`를 포함시켜 전달합니다.
2.  **`report_generator.py` 수정:** 전달받은 `attributeScores`를 직접 사용하도록 수정하고, 점수를 추정하는 로직을 제거합니다.