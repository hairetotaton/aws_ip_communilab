# CommuniLab 의뢰인 정보 PostgreSQL 스키마 설계

## 📋 개요

CommuniLab 통역 매칭 시스템의 의뢰인 정보 입력 폼에서 수집되는 데이터를 PostgreSQL에 효율적으로 저장하고 관리하기 위한 데이터베이스 스키마 설계 문서입니다.

## 🎯 현재 수집 데이터 분석

### 프론트엔드 폼 필드
현재 `/frontend/client-portal/src/components/SignUpForm.tsx`에서 수집하는 데이터:

| 필드 ID | 레이블 | 타입 | 필수여부 | 설명 |
|---------|--------|------|----------|------|
| `name` | 성함 | text | ✅ | 의뢰인 이름 |
| `company-name` | 회사명 | text | ⚠️ | 소속 회사 |
| `job-title` | 직함 | text | ⚠️ | 직책/직위 |
| `email` | Email address | email | ✅ | 이메일 주소 |
| `phone` | 휴대폰 번호 | tel | ✅ | 연락처 |

## 🏗️ 데이터베이스 아키텍처

### 전체 시스템 구조

```
CommuniLab 데이터베이스 아키텍처
├── 스키마: communilab
├── 마스터 데이터
│   ├── languages (언어)
│   ├── specialties (전문분야)
│   ├── project_types (프로젝트 유형)
│   └── locations (지역/위치)
├── 핵심 엔티티
│   ├── clients (의뢰인) ⭐ 현재 폼 데이터
│   ├── interpreters (통역사)
│   └── 관계 테이블들
├── 비즈니스 로직
│   ├── interpretation_requests (통역 요청)
│   ├── projects (프로젝트)
│   ├── matches (AI 매칭)
│   └── evaluations (평가)
└── 시스템 테이블
    ├── audit_logs (감사 로그)
    └── schema_migrations (스키마 버전)
```

## 📊 핵심 테이블 설계

### 1. 의뢰인 테이블 (clients) ⭐

**현재 폼 데이터를 직접 저장하는 핵심 테이블**

```sql
CREATE TABLE clients (
    -- 기본키
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 🎯 현재 수집 데이터
    name VARCHAR(100) NOT NULL,              -- 성함
    email VARCHAR(255) NOT NULL UNIQUE,      -- 이메일 (고유)
    phone VARCHAR(20) NOT NULL,              -- 휴대폰 번호
    company_name VARCHAR(200),               -- 회사명
    job_title VARCHAR(100),                  -- 직함
    
    -- 🔮 향후 확장 데이터
    preferred_language_id INTEGER REFERENCES languages(id),
    location_id INTEGER REFERENCES locations(id),
    company_size VARCHAR(20),                -- startup, sme, enterprise
    industry VARCHAR(100),                   -- 업종
    
    -- ⚙️ 시스템 관리
    status VARCHAR(20) DEFAULT 'pending' 
        CHECK (status IN ('pending', 'verified', 'active', 'inactive')),
    email_verified_at TIMESTAMP,
    phone_verified_at TIMESTAMP,
    
    -- 📊 메타데이터
    signup_source VARCHAR(50) DEFAULT 'web',
    referral_code VARCHAR(50),
    marketing_consent BOOLEAN DEFAULT false,
    
    -- 📝 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID
);
```

### 2. 마스터 데이터 테이블

#### 언어 마스터 (languages)
```sql
CREATE TABLE languages (
    id SERIAL PRIMARY KEY,
    code VARCHAR(5) NOT NULL UNIQUE,         -- ko, en, ja, zh
    name_ko VARCHAR(50) NOT NULL,            -- 한국어, 영어, 일본어
    name_en VARCHAR(50) NOT NULL,            -- Korean, English, Japanese
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 전문분야 마스터 (specialties)
```sql
CREATE TABLE specialties (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,        -- medical, legal, tech
    name_ko VARCHAR(100) NOT NULL,           -- 의료/제약, 법률/특허
    name_en VARCHAR(100) NOT NULL,
    parent_id INTEGER REFERENCES specialties(id), -- 계층 구조
    is_active BOOLEAN DEFAULT true
);
```

### 3. 비즈니스 로직 테이블

#### 통역 요청 (interpretation_requests)
```sql
CREATE TABLE interpretation_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    client_id UUID NOT NULL REFERENCES clients(id), -- 의뢰인 연결
    
    title VARCHAR(200) NOT NULL,
    description TEXT,
    project_type_id INTEGER REFERENCES project_types(id),
    
    -- 언어 쌍
    source_language_id INTEGER NOT NULL REFERENCES languages(id),
    target_language_id INTEGER NOT NULL REFERENCES languages(id),
    
    -- 일정 및 예산
    preferred_start_date DATE,
    estimated_duration_hours DECIMAL(5,2),
    budget_min DECIMAL(10,2),
    budget_max DECIMAL(10,2),
    
    status VARCHAR(20) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🔧 데이터 검증 및 제약조건

### 입력 데이터 검증 함수

```sql
-- 이메일 형식 검증
CREATE OR REPLACE FUNCTION validate_email(email TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$';
END;
$$ LANGUAGE plpgsql;

-- 한국 전화번호 검증
CREATE OR REPLACE FUNCTION validate_phone_kr(phone TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN phone ~ '^(01[016789]-?[0-9]{3,4}-?[0-9]{4}|01[016789][0-9]{7,8})$';
END;
$$ LANGUAGE plpgsql;
```

### 제약조건 적용

```sql
-- 의뢰인 테이블 제약조건
ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_email_format 
    CHECK (validate_email(email));

ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_phone_format 
    CHECK (validate_phone_kr(phone));

ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_name_length 
    CHECK (LENGTH(TRIM(name)) >= 2);
```

## 🔍 인덱싱 전략

### 성능 최적화를 위한 인덱스

```sql
-- 의뢰인 테이블 인덱스
CREATE INDEX idx_clients_email ON clients(email);
CREATE INDEX idx_clients_status ON clients(status);
CREATE INDEX idx_clients_company ON clients(company_name);
CREATE INDEX idx_clients_created_at ON clients(created_at);

-- 복합 인덱스
CREATE INDEX idx_clients_status_created ON clients(status, created_at DESC);

-- 전문 검색을 위한 인덱스
CREATE INDEX idx_clients_name_trgm ON clients USING gin (name gin_trgm_ops);
```

## 📱 API 통합 구조

### 프론트엔드 → 백엔드 데이터 흐름

```typescript
// 프론트엔드 타입 정의
interface ClientFormData {
  name: string;
  email: string;
  phone: string;
  companyName?: string;
  jobTitle?: string;
}

// API 엔드포인트
POST /api/clients
{
  "name": "김철수",
  "email": "kim.cs@company.com", 
  "phone": "010-1234-5678",
  "companyName": "테크회사",
  "jobTitle": "개발팀장"
}
```

### 백엔드 처리 로직

```sql
-- 1. 데이터 삽입
INSERT INTO clients (
    name, email, phone, company_name, job_title,
    status, signup_source
) VALUES (
    '김철수', 
    'kim.cs@company.com', 
    '010-1234-5678', 
    '테크회사', 
    '개발팀장',
    'pending',
    'web'
);

-- 2. 이메일 인증 대기 상태로 설정
-- 3. 환영 이메일 발송 큐 추가
```

## 🔐 보안 고려사항

### 1. 개인정보 보호
- 이메일, 전화번호 등 민감 정보는 암호화 저장 고려
- GDPR, 개인정보보호법 준수를 위한 데이터 보관 정책

### 2. 접근 제어
```sql
-- Row Level Security 설정 예시
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;

CREATE POLICY client_access_policy ON clients
    FOR ALL TO client_role
    USING (id = current_user_id());
```

### 3. 감사 로깅
```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(50) NOT NULL,
    operation VARCHAR(10) NOT NULL,
    record_id UUID NOT NULL,
    old_values JSONB,
    new_values JSONB,
    user_id UUID,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🚀 설치 및 구성 가이드

### 1. 데이터베이스 초기화

```bash
# PostgreSQL 데이터베이스 생성
createdb communilab -E UTF8 -l ko_KR.UTF-8

# 스키마 및 테이블 생성
psql -d communilab -f backend/database/migrations/001_initial_setup.sql
```

### 2. 마스터 데이터 시딩

```bash
# 기본 마스터 데이터 삽입
psql -d communilab -f backend/database/seeders/01_master_data.sql

# 샘플 데이터 (개발용)
psql -d communilab -f backend/database/seeders/02_sample_data.sql
```

### 3. 설정 확인

```sql
-- 스키마 설치 확인
SELECT * FROM schema_migrations;

-- 마스터 데이터 확인
SELECT COUNT(*) as language_count FROM languages;
SELECT COUNT(*) as specialty_count FROM specialties;
```

## 📈 향후 확장 계획

### 1. 추가 수집 예정 데이터
- 회사 규모 (startup, SME, enterprise)
- 업종 분류
- 선호 언어
- 위치 정보
- 마케팅 수신 동의

### 2. 고급 기능
- AI 기반 통역사 매칭 알고리즘
- 실시간 알림 시스템
- 프로젝트 관리 및 추적
- 평가 및 피드백 시스템

### 3. 성능 최적화
- 읽기 전용 복제본
- 인덱스 최적화
- 캐싱 전략
- 파티셔닝

## 💡 주요 설계 원칙

1. **확장성**: 현재 단순한 폼에서 시작하여 점진적 기능 확장
2. **정규화**: 데이터 중복 최소화 및 일관성 보장  
3. **성능**: 적절한 인덱싱 및 쿼리 최적화
4. **보안**: 개인정보보호 및 접근 제어
5. **감사**: 모든 변경사항 추적 및 로깅
6. **국제화**: 다국어 지원을 위한 구조

---

**📝 문서 버전**: v1.0  
**📅 작성일**: 2025-08-27  
**👨‍💻 작성자**: Backend Persona + Sequential Analysis  
**🔄 다음 업데이트**: API 명세서 및 ERD 다이어그램 추가