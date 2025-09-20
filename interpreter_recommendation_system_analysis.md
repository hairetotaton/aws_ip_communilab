# 통역가 추천 시스템 설계 및 구축 계획

## 1. 개요

본 문서는 프로젝트 정보(언어, 통역 종류, 산업 분야 등)와 평가 항목 우선순위를 기반으로 최적의 통역가 2인을 추천하는 AI 기반 추천 시스템의 설계 및 구축 계획을 기술한다. `translator_19_resume_eval_corrected.csv` 데이터를 활용하여 메타데이터 필터링과 LLM/알고리즘 기반 평가를 결합한 하이브리드 추천 모델을 제안한다.

## 2. 데이터 분석 (`translator_19_resume_eval_corrected.csv`)

- **정형 데이터 (메타데이터 필터링용):**
    - `Talent_ID`, `Name`: 통역가 식별자
    - `pjt_*` (e.g., `pjt_it`, `pjt_finance`): 산업 분야별 프로젝트 참여 여부. 필터링을 위한 핵심 메타데이터.
    - `Specialization_Tags`: 통역사의 전문 분야를 나타내는 태그. 메타데이터로 활용.
    - `Client_Feedback_Rating`, `Comlab_Feedback_Rating`: 상/중/하로 표기된 정량 평가 점수. 최종 랭킹 산정에 활용.

- **비정형 데이터 (임베딩 및 LLM 평가용):**
    - `education`, `work_experience`, `certifications`, `other_details`: 통역사의 학력, 상세 경력, 자격증 등 텍스트 기반 이력 정보. 통역사의 전문성과 경험을 파악하기 위한 핵심 데이터.
    - `Client_Feedback_Text`, `Comlab_Feedback_Text`: 고객 및 내부 평가자의 정성적 피드백. 통역사의 강점, 약점, 업무 스타일 등 뉘앙스를 파악하는 데 중요.

## 3. 메타데이터 구성 방안

1.  **통역가 프로필 DB 구축:**
    - RDBMS(예: PostgreSQL) 또는 NoSQL(예: MongoDB)을 사용하여 각 통역가(`Talent_ID`)별로 메타데이터를 저장하는 `Interpreters` 테이블/컬렉션을 생성한다.
    - **주요 필드:**
        - `talent_id` (PK)
        - `name`
        - `specializations` (Array/JSON): `Specialization_Tags`와 `pjt_*` 컬럼을 조합하여 생성. (예: `["IT", "Finance", "IPO"]`)
        - `language_pairs`: (현재 CSV에는 없으나, 향후 추가 필요. 예: `["ko-en", "en-ko"]`)
        - `interpretation_types`: (현재 CSV에는 없으나, 향후 추가 필요. 예: `["simultaneous", "consecutive"]`)
        - `avg_client_rating`: `Client_Feedback_Rating`을 숫자(예: 상=5, 중=3, 하=1)로 변환하여 저장.
        - `avg_comlab_rating`: `Comlab_Feedback_Rating`을 숫자로 변환하여 저장.

2.  **필터링 로직:**
    - 추천 요청 시, 프로젝트 정보(산업 분야, 언어, 통역 종류)를 기준으로 이 DB를 쿼리하여 1차 후보군을 선별한다.
    - SQL 예시: `SELECT talent_id FROM Interpreters WHERE 'IT' = ANY(specializations) AND 'ko-en' = ANY(language_pairs);`

## 4. 임베딩 전략

1.  **임베딩 대상 문서 생성:**
    - 각 통역가별로 분산된 텍스트 정보를 하나의 "종합 프로필 문서(Comprehensive Profile Document)"로 통합한다.
    - **포함할 내용:** `work_experience`, `other_details`(프로젝트 상세 경험), `Client_Feedback_Text`, `Comlab_Feedback_Text`(강점/약점 피드백)를 모두 이어붙인다. 이 과정에서 "경력: ...", "고객 피드백: ..."과 같이 섹션을 구분하는 텍스트를 추가하여 의미 구조를 명확히 한다.

2.  **임베딩 모델 선정:**
    - 한국어 데이터의 특성을 잘 이해하는 모델을 사용해야 한다.
    - **옵션 1 (Open Source):** `ko-sbert`, `ko-simcse` 등 HuggingFace에 공개된 한국어 임베딩 모델을 사용하여 자체 임베딩 파이프라인을 구축한다.
    - **옵션 2 (Managed Service):** OpenAI의 `text-embedding-3-large` 또는 Google AI의 `text-embedding-gecko` 같은 고성능 임베딩 API를 활용한다. 초기 개발 속도와 성능 면에서 유리하다.

3.  **벡터 DB 구축:**
    - 생성된 임베딩 벡터를 저장하고 빠르게 검색하기 위해 벡터 데이터베이스를 사용한다.
    - **대상:** `Pinecone`, `ChromaDB`, `FAISS` 등
    - **저장 구조:** 각 벡터는 해당 통역가의 `talent_id`와 매핑되어야 한다.

## 5. 추천 시스템 아키텍처 및 알고리즘

추천 프로세스는 3단계로 구성된다.

**Step 1: 메타데이터 기반 후보군 필터링 (Candidate Filtering)**

-   사용자가 프로젝트 정보(산업 분야, 통역 종류, 언어 등)를 입력하면, 이를 기반으로 구축된 **메타데이터 DB**를 쿼리하여 조건에 맞는 통역가 후보군(예: 10~20명)을 신속하게 선별한다.

**Step 2: LLM/알고리즘 기반 랭킹 (Ranking)**

-   **2-1. 의미론적 유사도 평가 (Semantic Similarity Scoring):**
    -   프로젝트의 상세 내용과 5가지 평가 우선순위를 조합하여 추천을 위한 **동적 쿼리(Dynamic Query)**를 생성한다.
        -   *예시: "이번 프로젝트는 IT 산업의 IPO 관련 행사로, 순발력이 뛰어나고 복잡한 금융 용어에 대한 이해도가 높은 통역사가 필요합니다. 특히 고객 응대 태도와 정확성을 최우선으로 봅니다."*
    -   이 동적 쿼리를 **동일한 임베딩 모델**을 사용해 쿼리 벡터(Query Vector)로 변환한다.
    -   **벡터 DB**에서 1단계에서 필터링된 후보군을 대상으로, 쿼리 벡터와 가장 유사한 통역사 벡터들을 코사인 유사도(Cosine Similarity) 기준으로 검색하여 상위 N명을 추출한다. 이 유사도 점수가 `semantic_score`가 된다.

-   **2-2. 정량적 평가 점수 결합 (Quantitative Score Integration):**
    -   `avg_client_rating`과 `avg_comlab_rating`을 가중치와 함께 `semantic_score`에 합산하여 최종 점수를 계산한다.

-   **최종 점수 (Final Score) 계산 알고리즘:**
    ```
    Final_Score = (w1 * semantic_score) + (w2 * avg_client_rating) + (w3 * avg_comlab_rating)
    ```
    -   `w1`, `w2`, `w3`는 비즈니스 요구사항과 실험을 통해 최적화될 가중치이다. (예: `w1=0.6`, `w2=0.25`, `w3=0.15`)

**Step 3: 최종 2인 추천 (Final Recommendation)**

-   계산된 `Final_Score`를 기준으로 후보군을 내림차순으로 정렬한다.
-   가장 점수가 높은 상위 2명의 통역사를 최종 추천 대상으로 선정하고, 그들의 프로필(이름, 주요 경력, 관련 피드백 등)을 추천 보고서 형태로 반환한다.

## 6. 구현 계획

1.  **1단계: 데이터 전처리 및 인프라 구축 (Data Preprocessing & Infra Setup)**
    -   CSV 데이터 파싱 및 정제 스크립트 작성.
    -   메타데이터 DB 스키마 설계 및 구축.
    -   임베딩 생성 및 벡터 DB 저장 파이프라인 구축 (초기 데이터 일괄 처리).
2.  **2단계: 백엔드 API 개발 (Backend API Development)**
    -   `/recommend` 엔드포인트 생성.
    -   API는 프로젝트 정보를 받아 위에서 설계한 3단계 추천 로직을 수행.
    -   최종 추천 결과(통역가 2인의 정보)를 JSON 형태로 반환.
3.  **3단계: 프론트엔드 개발 (Frontend Development)**
    -   프로젝트 정보 입력 폼 페이지 개발.
    -   백엔드 API 호출 후, 반환된 추천 결과를 시각적으로 명확하게 보여주는 추천 보고서 페이지 구현.

## 7. 구현 현황 요약 (2024-XX-XX)

- `translator_19_resume_eval_corrected.csv` 데이터를 기반으로 `backend/api/data/interpreters.json`을 생성하여 런타임 파싱 비용 없이 점수 계산에 활용하도록 구성함.
- `POST /api/recommendations` 엔드포인트를 추가하여 프로젝트 요구사항(언어, 통역 유형, 산업, 평가 우선순위 등)을 입력으로 받아 상위 2인의 통역사를 추천하며, 산업 매칭/언어 매칭/우선순위 점수 분해 등 상세 메타데이터를 함께 반환함.
- 프런트엔드 `ProjectInfoForm`를 상태 기반 폼으로 개편하여 제출 시 프로젝트 정보와 함께 추천 API를 호출하고, 신규 `RecommendationReportPage`에서 추천 보고서를 시각화함.
