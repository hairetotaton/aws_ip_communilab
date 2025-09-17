# CommuniLab AI 전문가 추천 알고리즘 설계

이 문서는 CommuniLab AI 전문가 추천 시스템의 핵심인 추천 알고리즘 설계에 관한 세부 내용을 담고 있습니다. 이 알고리즘은 커뮤니랩의 '현장 검증 데이터'를 활용하여 프로젝트 요구사항에 가장 적합한 전문가를 추천합니다.

## 추천 알고리즘 개요

### 하이브리드 접근 방식

CommuniLab 추천 시스템은 세 가지 주요 기법을 결합한 하이브리드 접근 방식을 채택합니다:

1. **콘텐츠 기반 필터링**: 전문가 프로필과 프로젝트 요구사항 간의 의미적 유사성 분석
2. **규칙 기반 필터링**: 필수 제약조건 적용 및 비즈니스 규칙 강제
3. **협업 필터링 요소**: 과거 매칭 및 피드백 데이터를 활용한 학습 컴포넌트

이 접근 방식은 높은 정확도와 설명 가능성을 모두 제공하며, 데이터가 증가함에 따라 점진적으로 개선됩니다.

## 알고리즘 단계별 상세 설명

```
┌────────────────────────────────────────────────────────────┐
│                     1단계: 하드 필터링                     │
│                                                            │
│  ● 언어 페어 매치 (필수 언어 지원)                        │
│  ● 날짜 가용성 (예약된 프로젝트와 겹치지 않음)            │
│  ● 위치/원격 요구사항 충족                                │
│  ● 예산 범위 내 요율                                      │
│  ● 필수 자격 요건 충족                                    │
└────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────┐
│                 2단계: 벡터 유사도 검색                    │
│                                                            │
│  ● 프로젝트 요구사항 텍스트 임베딩                        │
│  ● FAISS를 사용한 전문가 프로필 임베딩 검색               │
│  ● 코사인 유사도 계산 및 고속 검색                        │
│  ● 태그 분류법 기반 추가 유사도 점수                      │
└────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────┐
│                 3단계: 품질 및 적합성 점수                 │
│                                                            │
│  ● 현장 검증 데이터 기반 품질 점수                        │
│  ● 최신성에 따른 가중치 적용                              │
│  ● 증거 수에 따른 신뢰도 조정                             │
│  ● 스킬 및 산업 매칭 세부 점수                            │
└────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────┐
│                 4단계: 종합 점수 계산                      │
│                                                            │
│  ● 가중치 모델로 다차원 점수 통합                         │
│  ● 가용성, 요율, 위험요소 요인 적용                       │
│  ● 과거 피드백 데이터 반영                                │
│  ● 다양성 및 균형 고려                                    │
└────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────┐
│                 5단계: 재순위화 및 설명                    │
│                                                            │
│  ● 최종 순위 결정                                         │
│  ● 추천 이유 생성                                         │
│  ● 강점 및 위험 요소 추출                                 │
│  ● 추가 컨텍스트 데이터 첨부                              │
└────────────────────────────────────────────────────────────┘
```

### 1단계: 하드 필터링

추천 대상을 좁히는 첫 단계로, 필수 제약조건을 적용합니다.

#### 구현 세부사항:
```python
def apply_hard_filters(project_requirements, experts):
    filtered_experts = []
    
    for expert in experts:
        # 언어 페어 매치 검사
        if not matches_language_requirements(expert, project_requirements.languages):
            continue
            
        # 날짜 가용성 검사
        if not check_availability(expert, project_requirements.start_date, project_requirements.end_date):
            continue
            
        # 위치/원격 요구사항 검사
        if not location_compatible(expert, project_requirements.location_mode):
            continue
            
        # 예산 범위 내 요율 검사
        if not rate_within_budget(expert, project_requirements.budget_min, project_requirements.budget_max):
            continue
            
        # 필수 자격 요건 검사
        if not has_required_qualifications(expert, project_requirements.must_have_tags):
            continue
            
        filtered_experts.append(expert)
    
    return filtered_experts
```

이 단계에서는 SQL 쿼리로 많은 부분을 구현하여 성능을 최적화할 수 있습니다:

```sql
SELECT e.* FROM experts e
JOIN expert_languages el ON e.id = el.expert_id
JOIN availability_slots a ON e.id = a.expert_id
JOIN rate_cards r ON e.id = r.expert_id
WHERE
    -- 언어 요구사항 매치
    (el.language_code = :required_language AND el.proficiency_level >= :min_proficiency)
    -- 가용성 체크
    AND EXISTS (
        SELECT 1 FROM availability_slots a
        WHERE a.expert_id = e.id
        AND a.start_date <= :project_start_date
        AND a.end_date >= :project_end_date
    )
    -- 위치 호환성
    AND (:location_mode = 'remote' OR e.remote_ok = TRUE OR e.location = :preferred_location)
    -- 요율 체크
    AND EXISTS (
        SELECT 1 FROM rate_cards r
        WHERE r.expert_id = e.id
        AND r.rate_type = :rate_type
        AND r.amount <= :budget_max
    )
    -- 상태 체크
    AND e.status = 'active';
```

### 2단계: 벡터 유사도 검색

하드 필터링을 통과한 전문가들에 대해 의미적 유사도를 계산합니다.

#### 구현 세부사항:

**요구사항 임베딩 생성:**
```python
def create_requirement_embedding(project_requirements):
    # 구조화된 필드와 자유 텍스트 결합
    combined_text = f"""
    {project_requirements.title}
    {project_requirements.summary}
    {project_requirements.problem_statement}
    주요 기술: {', '.join(project_requirements.must_have_tags)}
    선호 기술: {', '.join(project_requirements.nice_to_have_tags)}
    산업: {project_requirements.industry}
    """
    
    # OpenAI 임베딩 API 호출
    embedding = openai_client.embeddings.create(
        input=combined_text,
        model="text-embedding-3-small"  # 또는 text-embedding-3-large
    ).data[0].embedding
    
    return embedding
```

**유사도 검색:**
```python
# FAISS를 사용한 유사도 검색
import faiss
import numpy as np

def vector_similarity_search(query_vector, expert_index, top_k=50):
    """
    FAISS를 사용한 벡터 유사도 검색
    """
    # 쿼리 벡터를 numpy 배열로 변환
    query_vector = np.array(query_vector).astype('float32').reshape(1, -1)
    
    # FAISS 인덱스에서 유사한 벡터 검색
    similarities, indices = expert_index.search(query_vector, top_k)
    
    return similarities[0], indices[0]
```

**태그 분류법 기반 추가 유사도:**
```python
def calculate_taxonomy_overlap(expert, requirements):
    must_have_matches = len(set(expert.tags).intersection(requirements.must_have_tags))
    nice_to_have_matches = len(set(expert.tags).intersection(requirements.nice_to_have_tags))
    
    # 가중치 적용
    total_must_have = len(requirements.must_have_tags) or 1  # 0으로 나누기 방지
    total_nice_to_have = len(requirements.nice_to_have_tags) or 1
    
    must_have_score = must_have_matches / total_must_have
    nice_to_have_score = nice_to_have_matches / total_nice_to_have
    
    # 80/20 가중치 적용
    taxonomy_score = 0.8 * must_have_score + 0.2 * nice_to_have_score
    
    return taxonomy_score
```

### 3단계: 품질 및 적합성 점수

현장 검증 데이터를 활용하여 품질 점수를 계산합니다.

#### 구현 세부사항:

**현장 검증 데이터 집계:**
```python
def calculate_quality_score(expert_id, requirement_context=None):
    # 모든 검증 데이터 가져오기
    verifications = get_expert_verifications(expert_id)
    
    if not verifications:
        return DEFAULT_QUALITY_SCORE, 0.0  # 낮은 신뢰도와 함께 기본 점수 반환
    
    # 최신성 가중치 (반감기 적용)
    today = datetime.now().date()
    half_life_days = 180  # 6개월
    decay_factor = math.log(2) / half_life_days
    
    weighted_scores = []
    total_weight = 0
    
    for v in verifications:
        days_since = (today - v.event_date).days
        weight = math.exp(-decay_factor * max(0, days_since))
        
        # 관련 있는 산업/주제에 추가 가중치
        if requirement_context and context_similarity(v, requirement_context) > 0.7:
            weight *= 1.5
            
        # 차원별 점수 평균
        dimension_avg = sum(v.dimensions.values()) / len(v.dimensions)
        weighted_scores.append(dimension_avg * weight)
        total_weight += weight
    
    # 가중 평균
    if total_weight > 0:
        quality_score = sum(weighted_scores) / total_weight
    else:
        quality_score = DEFAULT_QUALITY_SCORE
    
    # 신뢰도 계산 (베이지안 방식)
    confidence = 1.0 - (1.0 / (1 + 0.1 * len(verifications)))
    
    return quality_score, confidence
```

**스킬 매칭 세부 점수:**
```python
def calculate_skill_matching_details(expert, requirements):
    skill_details = {}
    
    for tag in requirements.must_have_tags:
        expert_skill = next((s for s in expert.skills if s.tag_id == tag.id), None)
        if expert_skill:
            skill_details[tag.name] = {
                "matched": True,
                "proficiency": expert_skill.proficiency_level,
                "years": expert_skill.years_used,
                "last_used": expert_skill.last_used_date,
                "is_verified": is_skill_verified(expert.id, tag.id)
            }
        else:
            skill_details[tag.name] = {"matched": False}
    
    return skill_details
```

### 4단계: 종합 점수 계산

다양한 차원의 점수를 가중 합산하여 종합 점수를 계산합니다.

#### 구현 세부사항:

**가중치 모델 적용:**
```python
def calculate_overall_score(expert, scores, match_config):
    # 기본 가중치 또는 구성에서 가중치 가져오기
    weights = match_config.weights if match_config else {
        "vector_similarity": 0.35,
        "taxonomy_overlap": 0.15,
        "quality": 0.25,
        "availability": 0.10,
        "rate_fit": 0.10,
        "risk_penalty": -0.05
    }
    
    # 각 차원 점수에 가중치 적용
    overall_score = (
        weights["vector_similarity"] * scores["vector_similarity"] +
        weights["taxonomy_overlap"] * scores["taxonomy_overlap"] +
        weights["quality"] * scores["quality"] * scores["quality_confidence"] +
        weights["availability"] * scores["availability"] +
        weights["rate_fit"] * scores["rate_fit"]
    )
    
    # 위험 요소에 대한 패널티 적용
    if scores.get("risk_level", 0) > 0:
        overall_score += weights["risk_penalty"] * scores["risk_level"]
    
    return min(1.0, max(0.0, overall_score))  # 0-1 범위로 제한
```

**가용성 점수 계산:**
```python
def calculate_availability_score(expert, project_start, project_end):
    # 완전 가용성 = 1.0, 부분 가용성 = 그 사이, 불가 = 0.0
    availability_slots = get_expert_availability(expert.id)
    
    if not availability_slots:
        return 0.5  # 가용성 정보 없음 - 중간 점수
    
    # 프로젝트 기간과 겹치는 가용성 슬롯 확인
    for slot in availability_slots:
        if slot.start_date <= project_start and slot.end_date >= project_end:
            return 1.0  # 완전히 가용함
        
        # 부분 겹침 확인
        if (slot.start_date <= project_end and slot.end_date >= project_start):
            # 겹치는 비율 계산
            project_days = (project_end - project_start).days
            overlap_start = max(slot.start_date, project_start)
            overlap_end = min(slot.end_date, project_end)
            overlap_days = (overlap_end - overlap_start).days
            
            return overlap_days / project_days
    
    return 0.0  # 가용성 없음
```

**요율 적합성 점수:**
```python
def calculate_rate_fit_score(expert, budget_min, budget_max):
    expert_rate = get_expert_rate(expert.id)
    
    if not expert_rate:
        return 0.5  # 요율 정보 없음 - 중간 점수
    
    if expert_rate <= budget_max:
        if expert_rate >= budget_min:
            # 예산 범위 내 - 최적
            return 1.0
        else:
            # 예산 최소값보다 낮음 - 여전히 좋음
            return 0.9
    else:
        # 예산 초과 - 초과 비율에 따라 감소
        overage = (expert_rate - budget_max) / budget_max
        return max(0.0, 1.0 - overage)
```

### 5단계: 재순위화 및 설명

최종 추천 결과를 생성하고 이유를 설명합니다.

#### 구현 세부사항:

**추천 이유 생성:**
```python
def generate_recommendation_reasons(expert, scores, skill_details):
    reasons = []
    
    # 가장 강한 스킬 매치 찾기
    matched_skills = [s for s in skill_details.values() if s.get("matched")]
    matched_skills.sort(key=lambda s: s.get("proficiency", 0), reverse=True)
    
    if matched_skills:
        top_skills = matched_skills[:3]
        skill_names = [s.name for s in top_skills]
        reasons.append(f"전문가는 요구된 핵심 기술({', '.join(skill_names)})에 높은 숙련도를 보유")
    
    # 현장 검증 데이터 기반 이유
    if scores["quality"] > 0.8 and scores["quality_confidence"] > 0.7:
        reasons.append(f"현장 검증 데이터에서 {scores['verification_count']}개의 높은 평가를 받음")
    
    # 관련 산업 경험
    relevant_experiences = get_relevant_experiences(expert.id, project_industry)
    if relevant_experiences:
        reasons.append(f"{relevant_experiences[0].company}에서 {project_industry} 산업 경험 보유")
    
    # 가용성 관련 이유
    if scores["availability"] > 0.9:
        reasons.append("프로젝트 일정에 완벽한 가용성 제공 가능")
    
    # 요율 적합성 관련 이유
    if scores["rate_fit"] > 0.9:
        reasons.append("예산 범위 내 경쟁력 있는 요율 제공")
    
    return reasons
```

**위험 요소 추출:**
```python
def identify_risk_factors(expert, scores, skill_details, requirements):
    risks = []
    
    # 검증되지 않은 필수 스킬
    unverified_must_haves = [
        skill for skill in requirements.must_have_tags 
        if skill in skill_details and 
        skill_details[skill].get("matched") and 
        not skill_details[skill].get("is_verified")
    ]
    if unverified_must_haves:
        risks.append(f"일부 필수 스킬({', '.join(unverified_must_haves)})이 아직 검증되지 않음")
    
    # 낮은 품질 점수 신뢰도
    if scores["quality_confidence"] < 0.4:
        risks.append(f"제한된 검증 데이터({scores['verification_count']}건)로 인한 신뢰도 낮음")
    
    # 미흡한 가용성
    if scores["availability"] < 0.7:
        risks.append("프로젝트 일정과 부분적으로만 가용성 일치")
    
    # 예산 초과 요율
    if scores["rate_fit"] < 0.7:
        risks.append("요율이 지정된 예산을 초과함")
    
    # 과거 문제 사례
    incidents = get_expert_incidents(expert.id)
    if incidents:
        risks.append(f"{len(incidents)}건의 보고된 문제 사례가 있음")
    
    return risks
```

## 고급 기능 및 최적화

### 콜드 스타트 문제 해결

새로운 전문가나 검증 데이터가 부족한 경우를 위한 전략:

```python
def handle_cold_start_experts(experts_with_scores, requirements):
    for expert in experts_with_scores:
        # 검증 데이터 부족 확인
        if expert["scores"]["quality_confidence"] < 0.3:
            # 이력서 기반 정보로 보완
            resume_based_score = analyze_resume_for_relevance(expert["expert"], requirements)
            
            # 신중하게 품질 점수 조정
            current_quality = expert["scores"]["quality"]
            expert["scores"]["quality"] = (current_quality + resume_based_score) / 2
            
            # 낮은 신뢰도 플래그 표시
            expert["low_confidence"] = True
    
    return experts_with_scores
```

### 공정성 및 다양성 보장

추천 결과의 공정성과 다양성을 위한 메커니즘:

```python
def ensure_diversity(ranked_experts, top_n=10):
    # 이미 상위 랭킹에 있는 특성 추적
    selected_experts = []
    seen_characteristics = set()
    
    # 선택된 전문가 특성 (예: 주요 산업, 배경 등)
    def get_characteristics(expert):
        return {
            expert.primary_industry,
            expert.background,
            # 기타 다양성 측정에 중요한 특성
        }
    
    # 상위 후보 중에서 다양성을 고려하여 선택
    candidates = ranked_experts[:min(len(ranked_experts), top_n * 3)]  # 후보군 확장
    
    for expert in candidates:
        # 이미 충분한 수가 선택되었다면 중단
        if len(selected_experts) >= top_n:
            break
        
        characteristics = get_characteristics(expert)
        
        # 충분히 다양하거나, 아직 선택된 전문가가 적은 경우
        if len(characteristics.intersection(seen_characteristics)) < 2 or len(selected_experts) < top_n // 2:
            selected_experts.append(expert)
            seen_characteristics.update(characteristics)
    
    # 후보 수가 부족하면 원래 순위로 채움
    while len(selected_experts) < top_n and len(selected_experts) < len(ranked_experts):
        next_candidate = ranked_experts[len(selected_experts)]
        selected_experts.append(next_candidate)
    
    return selected_experts
```

### 피드백 루프 및 학습

추천 알고리즘의 지속적인 개선을 위한 피드백 루프:

```python
def update_weights_from_feedback(match_config, feedback_data):
    # 피드백 데이터 분석
    successful_matches = [f for f in feedback_data if f.rating >= 4.0]
    unsuccessful_matches = [f for f in feedback_data if f.rating < 3.0]
    
    if not successful_matches and not unsuccessful_matches:
        return match_config  # 충분한 데이터 없음
    
    # 성공적인 매치와 실패한 매치의 평균 특성 비교
    successful_features = analyze_match_features(successful_matches)
    unsuccessful_features = analyze_match_features(unsuccessful_matches)
    
    # 가중치 조정
    new_weights = match_config.weights.copy()
    
    for feature, values in successful_features.items():
        if feature in unsuccessful_features:
            # 성공적인 매치에서 더 높은 특성이 있다면 가중치 증가
            if values["mean"] > unsuccessful_features[feature]["mean"]:
                new_weights[feature] *= 1.05  # 5% 증가
    
    # 가중치 정규화
    weight_sum = sum(new_weights.values())
    for key in new_weights:
        new_weights[key] /= weight_sum
    
    return match_config._replace(weights=new_weights)
```

### 성능 최적화

대규모 전문가 데이터베이스에서의 성능 최적화:

```python
def optimize_recommendation_pipeline(requirements, experts_count):
    # 단계별 필터링 전략
    if experts_count > 10000:
        # 1. 매우 큰 데이터셋: 먼저 하드 필터링 적용 (데이터베이스 수준)
        filtered_ids = apply_hard_filters_db(requirements)
        
        # 2. 태그 기반 초기 필터링 (인메모리 작업 감소)
        if len(filtered_ids) > 1000:
            filtered_ids = apply_tag_based_filtering(requirements, filtered_ids)
        
        # 3. 벡터 검색으로 상위 후보 추출 (최적화된 인덱스 사용)
        top_candidates = vector_search_optimized(requirements, filtered_ids, limit=200)
        
        # 4. 상세 점수 계산은 더 작은 후보 집합에만 적용
        scored_candidates = calculate_detailed_scores(requirements, top_candidates)
    else:
        # 작은 데이터셋: 더 직접적인 접근
        filtered_ids = apply_hard_filters_db(requirements)
        scored_candidates = calculate_detailed_scores(requirements, filtered_ids)
    
    # 최종 순위 및 설명
    ranked_results = rank_and_explain(scored_candidates, requirements)
    
    return ranked_results
```

## 알고리즘 평가 및 검증

### 오프라인 평가 메트릭

추천 알고리즘의 품질을 측정하기 위한 주요 메트릭:

```python
def evaluate_algorithm(test_cases, algorithm_version):
    results = {
        "precision_at_3": 0,
        "ndcg_at_10": 0,
        "mean_reciprocal_rank": 0,
        "diversity_score": 0,
        "explanation_quality": 0
    }
    
    for case in test_cases:
        # 알고리즘 실행
        recommendations = generate_recommendations(case.requirements, algorithm_version)
        
        # Precision@3: 상위 3개 추천 중 관련성 높은 비율
        relevant_in_top3 = sum(1 for r in recommendations[:3] if is_relevant(r, case.ground_truth))
        results["precision_at_3"] += relevant_in_top3 / 3
        
        # NDCG@10: 할인된 누적 이득
        results["ndcg_at_10"] += calculate_ndcg(recommendations[:10], case.ground_truth)
        
        # MRR: 첫 번째 관련 항목의 순위 역수
        first_relevant = next((i for i, r in enumerate(recommendations) if is_relevant(r, case.ground_truth)), None)
        if first_relevant is not None:
            results["mean_reciprocal_rank"] += 1 / (first_relevant + 1)
        
        # 다양성 점수
        results["diversity_score"] += calculate_diversity(recommendations[:10])
        
        # 설명 품질 평가
        results["explanation_quality"] += evaluate_explanations(recommendations[:5])
    
    # 평균 계산
    for key in results:
        results[key] /= len(test_cases)
    
    return results
```

### A/B 테스트 프레임워크

실제 사용 환경에서의 알고리즘 변형 테스트:

```python
def assign_ab_test_variant(user_id, test_name, variants=['A', 'B']):
    # 결정론적 할당 (사용자당 일관된 경험 유지)
    hash_value = hash(f"{user_id}:{test_name}") % 100
    
    # 기본 50/50 분할
    if hash_value < 50:
        return variants[0]
    else:
        return variants[1]

def track_ab_test_metrics(recommendation_id, variant, events):
    # 사용자 행동 추적 (클릭, 채택, 피드백 등)
    for event in events:
        log_ab_test_event(recommendation_id, variant, event.type, event.value)
    
    return True
```

## POC 구현 계획

### 1단계: 기본 추천 모델 구현
- 하드 필터링 및 기본 벡터 검색 구현
- 간단한 점수 계산 모델 개발
- 설명 생성을 위한 기본 로직 구현

### 2단계: 현장 검증 데이터 통합
- 현장 검증 데이터 스키마 구현
- 시간 기반 감소 및 신뢰도 계산 적용
- 품질 점수를 추천 모델에 통합

### 3단계: 알고리즘 개선 및 최적화
- 다양성 및 공정성 메커니즘 추가
- 콜드 스타트 문제 해결 로직 구현
- 성능 최적화 및 캐싱 전략 적용

### 4단계: 평가 및 피드백 루프
- 평가 메트릭 구현 및 모니터링
- 피드백 수집 및 분석 파이프라인 개발
- A/B 테스트 프레임워크 설정

## 결론

CommuniLab AI 전문가 추천 알고리즘은 현장 검증 데이터라는 독특한 자산을 활용하여 고품질의 전문가 추천을 제공합니다. 하이브리드 접근 방식은 정확성, 설명 가능성 및 지속적인 개선을 균형 있게 조합합니다.

이 알고리즘은 POC 단계에서 기본 기능으로 시작하여 점진적으로 고급 기능을 추가함으로써 효과적으로 구현될 수 있습니다. 현장 검증 데이터의 품질과 양이 증가함에 따라 추천의 정확도는 계속 향상될 것입니다.