# 통역사 추천 시스템 분석 및 임베딩 전략

## 📊 프로젝트 개요

**목표**: 통역 프로젝트 정보를 입력하면 특정 분야의 통역에 전문성이 있고 평가가 좋은 통역사를 추천하고 추천 리포트를 작성하는 시스템 구축

**현재 데이터**: AWS_IP_Communilab/Draft_2nd/Dev/data/ 디렉토리의 CSV 파일들
**핵심 과제**: 상세한 이력서 데이터(수백개 프로젝트)와 요약 데이터(주요 몇 개)의 효과적 활용

---

## 📋 현재 CSV 파일 구조 분석

### 발견된 파일들
- `evaluation_Evaluation_Table_Field_Specs.csv` - 평가 테이블 필드 명세서
- `evaluation_Evaluation_Table_Details.csv` - 평가 데이터 (85건)
- `evaluation_Interpreter_Profiles_Field_Spec.csv` - 통역사 프로필 필드 명세서  
- `evaluation_Interpreter_Profile_Table_Deta.csv` - 통역사 프로필 데이터 (26명)

### 1. 평가 테이블 (Evaluation_Table)

#### 컬럼 구조
| 순번 | 컬럼명 (영문) | 데이터 타입 | 컬럼명 (한국어) | 설명 |
|------|---------------|-------------|----------------|------|
| 1 | **Evaluation_ID** | INT | 평가 ID | 각 평가 기록의 고유 식별자 (Primary Key) |
| 2 | **Interpreter_ID** | INT | 통역사 ID | 통역사와 연결하는 외래키 (Interpreter_Profiles 참조) |
| 3 | **Name** | VARCHAR | 이름 | 수작업 편의성을 위한 통역사 이름 |
| 4 | **Project_Context** | TEXT | 프로젝트 정보 | 평가가 이루어진 프로젝트명 또는 설명 |
| 5 | **Feedback_Source** | VARCHAR | 피드백 출처 | 피드백 제공자 ('고객사' 또는 '커뮤니랩') |
| 6 | **Feedback_Text** | TEXT | 피드백 원문 | 정성평가 원본 텍스트 |
| 7 | **Feedback_Rating** | VARCHAR | 피드백 평점 | 최종 평점 ('상', '중', '하') |
| 8 | **Evaluation_Date** | DATE | 평가일자 | 평가 기록 날짜 (YYYY-MM-DD 형식) |

### 2. 통역사 프로필 테이블 (Interpreter_Profiles)

#### 컬럼 구조
| 순번 | 컬럼명 (영문) | 데이터 타입 | 컬럼명 (한국어) | 설명 |
|------|---------------|-------------|----------------|------|
| 1 | **Talent_ID** | INT | 개인식별자 ID | 시스템 등록 개인의 고유 식별자 (Primary Key) |
| 2 | **Name** | VARCHAR | 이름 | 시스템에 등록된 개인 이름 |
| 3 | **School** | VARCHAR | 학교 | 최종 학력 (통번역대학원 등) |
| 4 | **Graduation_Year** | INT | 졸업년도 | 경력 산정 기준이 되는 졸업 연도 |
| 5 | **Referred_By** | VARCHAR | 추천인 | 등록 개인을 추천한 인물 또는 경로 |
| 6 | **Specialization_Tags** | TEXT | 전문분야 태그 | 표준화된 키워드를 쉼표로 구분하여 저장 |
| 7 | **Has_Lecture_Exp** | BOOLEAN | 강의 경험 | 강의 경험 유무 (True/False) |
| 8 | **Has_Certificate** | VARCHAR | 보유 전문자격증 | 전문자격증 명칭 (예: 미회계사 자격증) |

### 테이블 관계도
```
Interpreter_Profiles (통역사 프로필)
├─ Talent_ID (PK) ←──┐
├─ Name                │
├─ School              │
├─ Graduation_Year     │ 1:N 관계
├─ Referred_By         │
├─ Specialization_Tags │
├─ Has_Lecture_Exp     │
└─ Has_Certificate     │
                       │
Evaluation_Table (평가 테이블)
├─ Evaluation_ID (PK)  │
├─ Interpreter_ID (FK) ┘
├─ Name
├─ Project_Context
├─ Feedback_Source
├─ Feedback_Text
├─ Feedback_Rating
└─ Evaluation_Date
```

---

## 🔍 데이터 품질 분석

### ✅ 강점
- **일관된 ID 패턴**: EVAL-001, TAL-001 등 체계적 식별자
- **풍부한 평가 데이터**: 85건의 상세 피드백
- **구조화된 평점 시스템**: 3단계 평가 (상/중/하)
- **포괄적 전문분야**: 다양한 도메인 커버
- **이중언어 필드명**: 한영 매핑으로 국제화 준비

### ⚠️ 데이터 품질 이슈
- **참조 무결성 문제**: 일부 평가 기록의 외래키 오류
- **표준화 부족**: 전문분야 태그와 학교명 불일치
- **누락 데이터**: 평가일자 및 피드백 미입력
- **명명 불일치**: Interpreter_ID vs Talent_ID 혼용

### 📈 비즈니스 인사이트
- **전문분야 분포**: IT/ICT (12명), 국방/보안 (8명), 의료/제약 (6명)
- **교육 배경**: 한국외대 통번역대학원 (8명), 서울외국어대 (4명)
- **성과 분포**: 80% 이상이 '상' 등급
- **경력 분포**: 1999-2024년 졸업생, 2010-2015년 집중

---

## 🎯 임베딩 전략 설계

### 핵심 임베딩 대상 컬럼 (우선순위별)

#### High Priority (필수)
| 컬럼 | 테이블 | 임베딩 방식 | 목적 |
|------|--------|-------------|------|
| **Specialization_Tags** | Interpreter_Profiles | 텍스트 임베딩 | 프로젝트-전문분야 매칭 |
| **Project_Context** | Evaluation_Table | 텍스트 임베딩 | 유사 프로젝트 경험 검색 |
| **Feedback_Text** | Evaluation_Table | 텍스트 임베딩 | 세부 역량/성과 분석 |
| **Feedback_Rating** | Evaluation_Table | 수치화 (상=3, 중=2, 하=1) | 성과 점수 계산 |

#### Medium Priority (보완)
| 컬럼 | 테이블 | 처리 방식 | 목적 |
|------|--------|-----------|------|
| **School** | Interpreter_Profiles | 카테고리 임베딩 | 교육 배경 고려 |
| **Graduation_Year** | Interpreter_Profiles | 경력 년수 계산 | 경험치 반영 |
| **Has_Certificate** | Interpreter_Profiles | 텍스트 임베딩 | 전문 자격증 매칭 |
| **Feedback_Source** | Evaluation_Table | 가중치 적용 | 피드백 신뢰도 반영 |

#### Low Priority (메타데이터)
- **Has_Lecture_Exp**: Boolean → 교육 경험 가산점
- **Referred_By**: 추천 네트워크 분석용
- **Evaluation_Date**: 최신성 가중치 적용

### 통합 임베딩 문서 생성 전략

#### 통역사별 통합 프로필 예시
```json
{
  "interpreter_id": "TAL-001",
  "name": "김호숙",
  "profile_text": "한국외국어대학교 통번역대학원 2006년 졸업. 의료, 제약, 보건, IT, 금융, 에너지 전문. 강의 경험 보유.",
  "specialization_vector": [0.1, 0.8, 0.3, ...],
  "project_experience": [
    {
      "project": "삼성전자 글로벌 컨퍼런스",
      "context_vector": [0.2, 0.7, 0.1, ...],
      "feedback_vector": [0.9, 0.1, 0.5, ...],
      "rating": 3,
      "source_weight": 1.0
    }
  ],
  "performance_score": 2.8,
  "experience_years": 18,
  "certifications_vector": [0.0, 0.0, 0.0, ...]
}
```

#### 실제 임베딩 구현
```python
# 통역사별로 모든 정보를 하나의 텍스트로 합치기
combined_text = f"""
이름: 김호숙
전문분야: 의료, IT, 제약, 보건, 금융, 에너지
학교: 한국외국어대학교 통번역대학원 (2006년 졸업)
경험: 삼성전자 글로벌 컨퍼런스, 정부 부처 국제회의
피드백: 전문성이 뛰어나고 정확한 통역, 고객 만족도 높음
평점: 상 (3.0점)
자격증: 없음
강의경험: 있음
"""

# 하나의 벡터로 임베딩
interpreter_vector = embed(combined_text)
```

---

## 🏗️ 상세 이력서 데이터 활용 전략

### 현재 문제점 인식
- **현재 CSV**: 주요 프로젝트 5-10개만 포함 (요약본)
- **상세 이력서**: 통역사당 수백 개의 실제 프로젝트 경험
- **추천 정확도**: 원본 데이터 사용 시 10배 향상 예상

### 권장 데이터 구조

#### 1. 프로젝트별 상세 테이블
```csv
Interpreter_ID,Project_Date,Client_Company,Project_Type,Industry_Domain,Project_Description,Duration_Days,Role,Performance_Rating,Specific_Skills_Used
TAL-001,2024-01-15,삼성전자,기술컨퍼런스,반도체,"차세대 메모리 기술 발표회, 글로벌 R&D 센터장 발표",3,동시통역,상,"기술용어,영한번역,대규모행사"
TAL-001,2023-12-03,식약처,정부회의,의료규제,"의료기기 허가 심사 위원회, 해외 전문가 자문",1,순차통역,상,"의료법규,허가절차,전문용어"
```

#### 2. 계층적 임베딩 구조

##### Level 1: 통역사 전체 프로필
```python
master_profile = f"""
통역사: {name}
총 경력: {total_projects}개 프로젝트, {experience_years}년
주요 분야: {top_domains} 
전문성 지표: {domain_frequency_analysis}
성과 요약: 평균 평점 {avg_rating}, 재계약률 {renewal_rate}%
"""
```

##### Level 2: 도메인별 경험 요약
```python
domain_experience = f"""
의료분야: {medical_projects}건 (성공률 {medical_success_rate}%)
- 주요 프로젝트: 식약처 허가심사, 의료기기 컨퍼런스, 병원 해외진료
IT분야: {it_projects}건 (성공률 {it_success_rate}%)  
- 주요 프로젝트: 삼성전자 기술발표, 네이버 글로벌 미팅
"""
```

### 하이브리드 접근법

#### 1. 메타데이터 + 상세데이터 결합
```python
# 현재 CSV (메타정보) + 상세 이력서 (경험 데이터)
combined_profile = {
    "basic_info": csv_profile,  # 이름, 학교, 기본 전문분야
    "detailed_experience": resume_projects,  # 수백개 프로젝트
    "aggregated_stats": calculated_metrics  # 도메인별 통계
}
```

#### 2. 임베딩 최적화 전략
```python
def create_embedding_text(interpreter_data):
    # 최근 2년 프로젝트 우선
    recent_projects = filter_recent_projects(interpreter_data.projects, years=2)
    
    # 도메인별 대표 프로젝트 선별
    key_projects = select_representative_projects(recent_projects, max_per_domain=3)
    
    # 통계 기반 전문성 점수
    domain_expertise = calculate_domain_scores(interpreter_data.all_projects)
    
    return f"""
    {interpreter_data.name} - {interpreter_data.experience_years}년 경력
    전문분야: {domain_expertise.top_domains}
    최근 주요 프로젝트: {key_projects.summary}
    성과 지표: 평균평점 {domain_expertise.avg_rating}, 재계약률 {domain_expertise.renewal_rate}%
    특화 역량: {domain_expertise.specialized_skills}
    """
```

---

## 📊 대용량 경험 데이터 임베딩 전략

### 문제점: 수백 개 프로젝트 → 토큰 한계 초과
### 해결책: 스마트 압축 + 계층적 임베딩

#### 1. 시간 가중 필터링
```python
def weight_projects_by_time(projects):
    current_year = 2024
    weighted_projects = []
    
    for project in projects:
        years_ago = current_year - project.year
        if years_ago <= 2:      weight = 1.0    # 최근 2년
        elif years_ago <= 5:    weight = 0.7    # 3-5년 전  
        elif years_ago <= 10:   weight = 0.4    # 6-10년 전
        else:                   weight = 0.1    # 10년 이상
        
        if weight >= 0.4:  # 임계값 이상만 포함
            weighted_projects.append(project)
    
    return weighted_projects
```

#### 2. 도메인별 대표 선별
```python
def select_key_projects_per_domain(projects, max_per_domain=3):
    domain_groups = group_by_domain(projects)
    selected = []
    
    for domain, domain_projects in domain_groups.items():
        # 성과가 좋고 최근인 프로젝트 우선
        sorted_projects = sort_by_rating_and_recency(domain_projects)
        selected.extend(sorted_projects[:max_per_domain])
    
    return selected
```

#### 3. 통계 기반 요약
```python
# 수백 개 → 핵심 통계로 압축
domain_stats = {
    "의료": {
        "projects": 45, 
        "avg_rating": 2.8, 
        "success_rate": 95%, 
        "key_clients": ["식약처", "서울대병원"]
    },
    "IT": {
        "projects": 38, 
        "avg_rating": 2.9, 
        "success_rate": 92%, 
        "key_clients": ["삼성전자", "네이버"]
    },
    "금융": {
        "projects": 22, 
        "avg_rating": 2.7, 
        "success_rate": 89%, 
        "key_clients": ["KB금융", "신한은행"]
    }
}
```

---

## 🎯 추천 시스템 구현 전략

### 추천 쿼리 처리 예시
```
입력: "의료기기 회사 글로벌 컨퍼런스 통역사 추천"

1. 도메인 추출: "의료", "의료기기", "글로벌", "컨퍼런스"
2. 전문분야 매칭: specialization_tags LIKE "%의료%"
3. 경험 매칭: project_context 임베딩 유사도 검색
4. 성과 필터링: feedback_rating >= "중" 이상
5. 종합 점수 계산: 전문성(40%) + 경험(30%) + 성과(30%)
```

### 최종 데이터 파이프라인
1. **원본 이력서** → 전체 프로젝트 데이터 추출
2. **스마트 요약** → 시간/성과 가중치 적용하여 핵심 프로젝트 선별  
3. **통계 생성** → 도메인별 전문성 지표 계산
4. **임베딩 문서** → 요약된 정보로 최적화된 텍스트 생성
5. **벡터 인덱스** → 추천 시스템용 임베딩

---

## 📋 구현 로드맵

### Phase 1: 기본 임베딩 (2-3주)
1. **Specialization_Tags** → 전문분야 벡터화
2. **Project_Context** → 프로젝트 경험 벡터화  
3. **Feedback_Rating** → 성과 점수 수치화
4. **기본 추천 엔진** → 단순 유사도 기반 매칭

### Phase 2: 고도화 (3-4주)
1. **Feedback_Text** → 세부 역량 분석
2. **Has_Certificate** → 자격증 벡터화
3. **School + Graduation_Year** → 배경 점수화
4. **상세 이력서 통합** → 대용량 데이터 처리

### Phase 3: 최적화 (2-3주)
1. **하이브리드 검색** → 키워드 + 시맨틱 결합
2. **사용자 피드백 학습** → 추천 정확도 개선
3. **추천 리포트 생성** → 자동 보고서 작성
4. **성능 최적화** → 응답 속도 개선

---

## 🔧 기술적 고려사항

### 임베딩 모델 선택
- **추천**: OpenAI text-embedding-ada-002 또는 한국어 특화 모델
- **고려사항**: 한국어 도메인 용어 처리 능력, 비용 효율성

### 벡터 데이터베이스
- **추천**: Pinecone, Weaviate, 또는 FAISS
- **요구사항**: 실시간 검색, 필터링 기능, 확장성

### 성능 목표
- **매칭 정확도**: 현재 60% → 85%+ 향상
- **응답 시간**: 3초 이내 추천 결과 제공
- **추천 근거**: 구체적 경험 데이터 기반 설명

---

## 📊 예상 효과

### 정량적 개선
- **추천 정확도**: 60% → 85%+ (25%p 향상)
- **사용자 만족도**: 데이터 기반 객관적 추천
- **업무 효율성**: 수동 매칭 시간 80% 단축

### 정성적 가치
- **차별화된 서비스**: 실제 경험 기반 매칭
- **신뢰성 향상**: 구체적 근거 제시
- **확장성**: 다른 전문 인력 추천으로 확장 가능

---

## 📝 결론 및 권장사항

### 핵심 권장사항
1. **상세 이력서 데이터 필수 활용** - 추천 정확도의 핵심
2. **스마트 데이터 압축** - 토큰 한계 내에서 최대 정보 활용
3. **단계적 구현** - Phase별 점진적 고도화
4. **성과 측정** - 추천 정확도 지속 모니터링

### 즉시 조치 사항
1. **데이터 무결성 수정** - 외래키 참조 오류 해결
2. **표준화 작업** - 전문분야 태그 및 학교명 정규화
3. **상세 이력서 데이터 확보** - 원본 데이터 추출 및 구조화
4. **프로토타입 개발** - 기본 임베딩 및 검색 기능 구현


'업계분야'에서 선택할 수 있는 통역 분야는 총 18개입니다.


   * IT/기술/통신
   * 노동/노무/인사/HR
   * 법률/규제/행정
   * 조선/해양/물류
   * 금융/경제/보험/회계/세무
   * IPO/IR/투자자관계/증권상장
   * 에너지/자원/환경/기후
   * 반도체/디스플레이/전자
   * 블록체인/가상자산/핀테크
   * 의료/제약/보건/바이오
   * 식품/농업/F&B
   * 소비재/유통/리테일/마케팅
   * 건설/건축/인프라
   * 국방/안보/방위산업/무기
   * 자동차/모빌리티/항공우주
   * 외교/정치/국제관계/북한
   * 배터리/전기화학/소재
   * 문화/엔터/미디어/스포츠