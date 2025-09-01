# CommuniLab AI 전문가 추천 시스템 데이터 모델 설계

이 문서는 CommuniLab AI 전문가 추천 시스템의 데이터 모델 설계에 대한 상세 내용을 담고 있습니다. 데이터 모델은 시스템의 핵심 기능인 전문가 프로필과 프로젝트 요구사항 간의 최적 매칭을 위한 기반을 제공합니다.

## 데이터베이스 선택

**PostgreSQL + FAISS**
- PostgreSQL: 관계형 데이터 저장, 트랜잭션 지원 및 데이터 무결성 보장
- FAISS: 고성능 벡터 검색, 대규모 데이터 처리
- 분리된 구조로 각각의 최적화된 성능 확보
- 다양한 벡터 인덱싱 알고리즘 지원

## 핵심 엔티티 관계 다이어그램

```
┌──────────────┐       ┌────────────────┐       ┌────────────────┐
│ Organization │◄──────┤ Project        │◄──────┤ ProjectRole    │
└──────────────┘       └────────────────┘       └────────────────┘
                                                        │
                                                        │
┌──────────────┐                                        │
│ TagGroup     │                                        │
└──────────────┘                                        │
       │                                                │
       │                                                │
       ▼                                                ▼
┌──────────────┐       ┌────────────────┐       ┌────────────────┐
│ Tag          │◄──────┤ RequirementSet │       │ MatchingRun    │
└──────────────┘       └────────────────┘       └────────────────┘
       ▲                                                │
       │                                                │
       │                                                │
┌──────────────┐                                        ▼
│ ExpertTag    │                               ┌────────────────┐
└──────────────┘                               │ RecommResult   │
       ▲                                       └────────────────┘
       │                                                │
       │                                                │
┌──────────────┐       ┌────────────────┐               │
│ ExpertProfile│──────►│ Verification   │               │
└──────────────┘       └────────────────┘               │
       │                                                │
       │                                                │
       ▼                                                ▼
┌──────────────┐       ┌────────────────┐       ┌────────────────┐
│ Availability │       │ Experience     │       │ CandidateStatus│
└──────────────┘       └────────────────┘       └────────────────┘
                                                        │
                                                        │
┌──────────────┐       ┌────────────────┐               │
│ RateCard     │       │ Engagement     │◄──────────────┘
└──────────────┘       └────────────────┘
                               │
                               │
                               ▼
                       ┌────────────────┐
                       │ Feedback       │
                       └────────────────┘
```

## 핵심 테이블 정의

### 1. 전문가 관련 테이블

#### experts (전문가 프로필)
```sql
CREATE TABLE experts (
    id SERIAL PRIMARY KEY,
    full_name TEXT NOT NULL,
    headline TEXT,
    email TEXT UNIQUE,
    phone TEXT,
    bio TEXT,
    location TEXT,
    timezone TEXT,
    years_experience INTEGER,
    remote_ok BOOLEAN DEFAULT TRUE,
    travel_ok BOOLEAN DEFAULT FALSE,
    verified_status TEXT DEFAULT 'unverified',
    source_channel TEXT,
    rating_avg DECIMAL(3,2),
    profile_completeness INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    visibility TEXT DEFAULT 'external',
    status TEXT DEFAULT 'active'
);
```

#### expert_languages (전문가 언어 능력)
```sql
CREATE TABLE expert_languages (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    language_code TEXT NOT NULL,
    proficiency_level TEXT NOT NULL,
    direction TEXT, -- 예: KR->EN, EN->KR
    is_primary BOOLEAN DEFAULT FALSE
);
```

#### tags (태그 - 스킬, 산업, 도구, 방법론 등)
```sql
CREATE TABLE tags (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL, -- 'skill', 'industry', 'tool', 'method', 'language'
    group_id INTEGER REFERENCES tag_groups(id),
    synonyms JSONB,
    description TEXT
);
```

#### tag_groups (태그 그룹)
```sql
CREATE TABLE tag_groups (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT
);
```

#### expert_tags (전문가-태그 관계)
```sql
CREATE TABLE expert_tags (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    tag_id INTEGER REFERENCES tags(id),
    proficiency_level INTEGER CHECK (proficiency_level BETWEEN 1 AND 5),
    years_used DECIMAL(4,1),
    last_used_date DATE,
    is_primary BOOLEAN DEFAULT FALSE,
    UNIQUE(expert_id, tag_id)
);
```

#### expert_embeddings (전문가 벡터 임베딩)
```sql
CREATE TABLE expert_embeddings (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    embedding_id TEXT NOT NULL, -- FAISS에서의 임베딩 ID
    vector_dimension INTEGER NOT NULL DEFAULT 1536, -- 벡터 차원
    model_name TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
-- FAISS 인덱스 정보를 별도 관리
CREATE INDEX idx_expert_embeddings_expert_id ON expert_embeddings(expert_id);
```

#### expert_verifications (전문가 현장 검증 데이터)
```sql
CREATE TABLE expert_verifications (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    project_id INTEGER REFERENCES projects(id),
    verifier_id INTEGER REFERENCES users(id),
    event_date DATE NOT NULL,
    dimensions JSONB NOT NULL, -- 언어 정확성, 전문성, 태도, 시간 엄수 등
    notes TEXT,
    incident_flags JSONB,
    attachments TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### rate_cards (요율 카드)
```sql
CREATE TABLE rate_cards (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    currency TEXT NOT NULL,
    rate_type TEXT NOT NULL, -- 'hourly', 'daily', 'event'
    amount DECIMAL(10,2) NOT NULL,
    min_hours INTEGER,
    negotiable BOOLEAN DEFAULT TRUE,
    effective_from DATE,
    effective_to DATE
);
```

#### availability_slots (가용성)
```sql
CREATE TABLE availability_slots (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    hours_per_week INTEGER,
    time_to_start TEXT, -- 예: '2 weeks'
    notes TEXT
);
```

#### experience_records (경험 기록)
```sql
CREATE TABLE experience_records (
    id SERIAL PRIMARY KEY,
    expert_id INTEGER REFERENCES experts(id),
    role_title TEXT NOT NULL,
    company TEXT NOT NULL,
    industry_tag_id INTEGER REFERENCES tags(id),
    start_date DATE,
    end_date DATE,
    responsibilities TEXT,
    achievements TEXT
);
```

### 2. 프로젝트 및 요구사항 관련 테이블

#### organizations (조직)
```sql
CREATE TABLE organizations (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT,
    billing_info JSONB,
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### projects (프로젝트)
```sql
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    org_id INTEGER REFERENCES organizations(id),
    owner_user_id INTEGER REFERENCES users(id),
    title TEXT NOT NULL,
    summary TEXT,
    problem_statement TEXT,
    deliverables TEXT[],
    engagement_type TEXT,
    start_target DATE,
    end_target DATE,
    budget_min DECIMAL(10,2),
    budget_max DECIMAL(10,2),
    currency TEXT DEFAULT 'KRW',
    location_mode TEXT, -- 'remote', 'hybrid', 'on-site'
    timezone TEXT,
    language TEXT,
    confidentiality_level TEXT,
    status TEXT DEFAULT 'draft',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### project_roles (프로젝트 역할)
```sql
CREATE TABLE project_roles (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id),
    title TEXT NOT NULL DEFAULT 'Primary Expert',
    headcount INTEGER DEFAULT 1,
    seniority TEXT,
    hiring_priority TEXT DEFAULT 'normal',
    status TEXT DEFAULT 'open'
);
```

#### requirement_sets (요구사항 세트)
```sql
CREATE TABLE requirement_sets (
    id SERIAL PRIMARY KEY,
    project_role_id INTEGER REFERENCES project_roles(id),
    free_text_requirements TEXT,
    min_years_experience INTEGER,
    rate_cap DECIMAL(10,2),
    currency TEXT DEFAULT 'KRW',
    travel_required BOOLEAN DEFAULT FALSE,
    work_hours_per_week INTEGER,
    location_constraints TEXT[],
    language_requirements JSONB,
    strictness INTEGER DEFAULT 5, -- 1-10 scale
    custom_weights JSONB -- overrides for scoring weights
);
```

#### requirement_tags (요구사항-태그 관계)
```sql
CREATE TABLE requirement_tags (
    id SERIAL PRIMARY KEY,
    requirement_set_id INTEGER REFERENCES requirement_sets(id),
    tag_id INTEGER REFERENCES tags(id),
    is_must_have BOOLEAN DEFAULT FALSE,
    importance INTEGER CHECK (importance BETWEEN 1 AND 10),
    UNIQUE(requirement_set_id, tag_id)
);
```

#### requirement_embeddings (요구사항 벡터 임베딩)
```sql
CREATE TABLE requirement_embeddings (
    id SERIAL PRIMARY KEY,
    requirement_set_id INTEGER REFERENCES requirement_sets(id),
    embedding_id TEXT NOT NULL, -- FAISS에서의 임베딩 ID
    vector_dimension INTEGER NOT NULL DEFAULT 1536, -- 벡터 차원
    model_name TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
CREATE INDEX idx_requirement_embeddings_requirement_set_id ON requirement_embeddings(requirement_set_id);
```

### 3. 매칭 및 추천 관련 테이블

#### matching_runs (매칭 실행)
```sql
CREATE TABLE matching_runs (
    id SERIAL PRIMARY KEY,
    project_role_id INTEGER REFERENCES project_roles(id),
    match_config_id INTEGER REFERENCES match_configs(id),
    created_by_user_id INTEGER REFERENCES users(id),
    method_version TEXT,
    status TEXT DEFAULT 'processing',
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE
);
```

#### match_configs (매칭 구성)
```sql
CREATE TABLE match_configs (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,
    scope TEXT DEFAULT 'global', -- 'global', 'org', 'project'
    scope_id INTEGER, -- organization_id or project_id if applicable
    created_by INTEGER REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### criterion_weights (기준 가중치)
```sql
CREATE TABLE criterion_weights (
    id SERIAL PRIMARY KEY,
    match_config_id INTEGER REFERENCES match_configs(id),
    criterion TEXT NOT NULL, -- 'skill', 'industry', 'availability', etc
    weight DECIMAL(3,2) CHECK (weight BETWEEN 0 AND 1),
    UNIQUE(match_config_id, criterion)
);
```

#### recommendation_results (추천 결과)
```sql
CREATE TABLE recommendation_results (
    id SERIAL PRIMARY KEY,
    matching_run_id INTEGER REFERENCES matching_runs(id),
    expert_id INTEGER REFERENCES experts(id),
    rank INTEGER NOT NULL,
    overall_score DECIMAL(5,4),
    per_criterion_scores JSONB, -- 기준별 점수
    highlights JSONB, -- 강점 목록
    risks JSONB, -- 위험 요소
    explanation TEXT, -- 추천 이유 설명
    rate_estimate DECIMAL(10,2),
    availability_summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### candidate_statuses (후보자 상태)
```sql
CREATE TABLE candidate_statuses (
    id SERIAL PRIMARY KEY,
    project_role_id INTEGER REFERENCES project_roles(id),
    expert_id INTEGER REFERENCES experts(id),
    status TEXT NOT NULL, -- 'shortlisted', 'rejected', 'backup', 'contacted', 'interviewing', 'hired', 'withdrawn'
    reason TEXT,
    created_by INTEGER REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(project_role_id, expert_id)
);
```

#### engagements (계약)
```sql
CREATE TABLE engagements (
    id SERIAL PRIMARY KEY,
    project_role_id INTEGER REFERENCES project_roles(id),
    expert_id INTEGER REFERENCES experts(id),
    start_date DATE NOT NULL,
    end_date DATE,
    rate DECIMAL(10,2) NOT NULL,
    currency TEXT NOT NULL,
    contract_id TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### feedback (피드백)
```sql
CREATE TABLE feedback (
    id SERIAL PRIMARY KEY,
    engagement_id INTEGER REFERENCES engagements(id),
    rater_type TEXT NOT NULL, -- 'client', 'expert'
    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
    dimensions JSONB, -- 차원별 평가
    comments TEXT,
    nps INTEGER CHECK (nps BETWEEN 0 AND 10),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### 4. 기타 보조 테이블

#### users (사용자)
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    org_id INTEGER REFERENCES organizations(id),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    timezone TEXT,
    role TEXT DEFAULT 'client',
    status TEXT DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

#### attachments (첨부 파일)
```sql
CREATE TABLE attachments (
    id SERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL, -- 'project', 'expert', 'engagement', etc
    entity_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    type TEXT,
    size INTEGER,
    privacy TEXT DEFAULT 'internal', -- 'public', 'internal', 'confidential'
    uploaded_by INTEGER REFERENCES users(id),
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    url TEXT
);
```

#### audit_logs (감사 로그)
```sql
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    before JSONB,
    after JSONB,
    actor_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

## 데이터 모델 주요 특징

1. **현장 검증 데이터 구조화**
   - `expert_verifications` 테이블을 통한 실제 현장 경험 기록
   - 다양한 역량 차원(`dimensions` JSONB 필드)을 통해 언어적 정확성, 전문성, 태도 등 평가
   - 시간에 따른 가중치 계산이 가능하도록 날짜 정보 포함

2. **벡터 임베딩과 메타데이터 통합**
   - 전문가 프로필과 요구사항 모두에 대한 벡터 임베딩 저장
   - FAISS를 사용한 고성능 벡터 검색 지원
   - PostgreSQL에서 임베딩 메타데이터 관리, FAISS에서 벡터 데이터 처리
   - 임베딩 버전 및 모델 정보 추적

3. **유연한 태그 시스템**
   - 스킬, 산업, 도구, 방법론 등 다양한 분류를 위한 통합 태그 시스템
   - 전문가와 요구사항 모두에 태그 적용 가능
   - 숙련도 및 중요도 정보 포함

4. **다차원 평가 구조**
   - 추천 결과에 전체 점수와 차원별 점수 모두 포함
   - 강점과 위험 요소를 구조화된 형태로 저장
   - 설명 가능성을 위한 텍스트 필드 제공

5. **매칭 구성 유연성**
   - 다양한 매칭 구성을 정의하고 재사용 가능
   - 기준별 가중치를 통한 맞춤형 추천
   - 전역, 조직, 프로젝트 수준의 구성 지원

## 성능 및 확장성 고려사항

1. **인덱스 전략**
   - FAISS에서 벡터 인덱싱 (IVF, HNSW 등 다양한 알고리즘 선택 가능)
   - PostgreSQL에서 자주 검색되는 필드에 B-tree 인덱스 적용
   - JSONB 필드에 GIN 인덱스 사용 고려

2. **파티셔닝 가능성**
   - 대규모 데이터의 경우 `expert_verifications`, `recommendation_results` 등의 테이블 파티셔닝 고려
   - 조직별 또는 시간별 파티셔닝 전략 검토

3. **확장 계획**
   - PostgreSQL: 초기에는 단일 인스턴스로 시작, 데이터 증가에 따라 읽기 복제본 추가
   - FAISS: 인메모리 방식으로 시작, 데이터 증가시 분산 FAISS 또는 GPU 가속 활용
   - 필요시 다른 벡터 검색 서비스(예: Pinecone, Weaviate)로 마이그레이션 가능

## 데이터 흐름 및 연관 관계

데이터 모델의 주요 흐름은 다음과 같습니다:

1. **전문가 프로필 생성 및 강화**
   - 기본 정보 → 태그 및 스킬 추가 → 경험 기록 → 현장 검증 데이터 수집
   - 모든 정보가 결합되어 전문가의 완전한 프로필 구성

2. **프로젝트 및 요구사항 정의**
   - 프로젝트 생성 → 역할 정의 → 요구사항 세트 작성 → 필수/선호 태그 지정
   - 요구사항은 구조화된 형태(태그)와 자유 텍스트 모두 지원

3. **매칭 및 추천 프로세스**
   - 요구사항 임베딩 생성 → 매칭 구성 선택 → 매칭 실행 → 추천 결과 생성
   - 결과는 순위, 점수, 설명 및 시각적 표현 포함

4. **피드백 및 개선 루프**
   - 추천 → 후보자 상태 관리 → 계약 → 피드백 수집
   - 피드백 데이터는 향후 추천 알고리즘 개선에 활용

이 데이터 모델은 POC 단계에서 시작하여 프로덕션 규모로 확장 가능하도록 설계되었으며, PostgreSQL과 FAISS의 결합을 통해 관계형 데이터와 고성능 벡터 검색을 모두 지원합니다. 특히 CommuniLab의 독특한 '현장 검증 데이터'를 효과적으로 활용하는 데 초점을 맞추고 있습니다.