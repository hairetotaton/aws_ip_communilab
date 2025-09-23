-- ==========================================
-- 데이터 검증 및 제약조건
-- ==========================================

SET search_path TO communilab, public;

-- 이메일 검증 함수
CREATE OR REPLACE FUNCTION validate_email(email TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$';
END;
$$ LANGUAGE plpgsql;

-- 전화번호 검증 함수 (한국 형식)
CREATE OR REPLACE FUNCTION validate_phone_kr(phone TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    -- 01X-XXXX-XXXX 또는 숫자만 010XXXXXXXX 형식
    RETURN phone ~ '^(01[016789]-?[0-9]{3,4}-?[0-9]{4}|01[016789][0-9]{7,8})$';
END;
$$ LANGUAGE plpgsql;

-- 비밀번호 강도 검증 (향후 사용자 인증용)
CREATE OR REPLACE FUNCTION validate_password_strength(password TEXT)
RETURNS BOOLEAN AS $$
BEGIN
    -- 최소 8자, 대소문자, 숫자, 특수문자 포함
    RETURN LENGTH(password) >= 8 
        AND password ~ '[a-z]' 
        AND password ~ '[A-Z]' 
        AND password ~ '[0-9]' 
        AND password ~ '[^A-Za-z0-9]';
END;
$$ LANGUAGE plpgsql;

-- 날짜 범위 검증 함수
CREATE OR REPLACE FUNCTION validate_date_range(start_date DATE, end_date DATE)
RETURNS BOOLEAN AS $$
BEGIN
    RETURN start_date <= end_date AND start_date >= CURRENT_DATE;
END;
$$ LANGUAGE plpgsql;

-- 클라이언트 테이블 제약조건 추가
ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_email_format 
    CHECK (validate_email(email));

ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_phone_format 
    CHECK (validate_phone_kr(phone));

ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_name_length 
    CHECK (LENGTH(TRIM(name)) >= 2);

ALTER TABLE clients 
    ADD CONSTRAINT chk_clients_company_size 
    CHECK (company_size IS NULL OR company_size IN ('startup', 'sme', 'enterprise'));

-- 통역사 테이블 제약조건 추가
ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_email_format 
    CHECK (validate_email(email));

ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_phone_format 
    CHECK (phone IS NULL OR validate_phone_kr(phone));

ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_experience_years 
    CHECK (experience_years IS NULL OR experience_years >= 0);

ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_graduation_year 
    CHECK (graduation_year IS NULL OR (graduation_year >= 1970 AND graduation_year <= EXTRACT(YEAR FROM CURRENT_DATE)));

ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_rating_range 
    CHECK (overall_rating >= 0.00 AND overall_rating <= 5.00);

ALTER TABLE interpreters 
    ADD CONSTRAINT chk_interpreters_success_rate 
    CHECK (success_rate >= 0.00 AND success_rate <= 100.00);

-- 통역 요청 테이블 제약조건
ALTER TABLE interpretation_requests 
    ADD CONSTRAINT chk_requests_date_range 
    CHECK (preferred_end_date IS NULL OR preferred_start_date IS NULL OR preferred_start_date <= preferred_end_date);

ALTER TABLE interpretation_requests 
    ADD CONSTRAINT chk_requests_budget_range 
    CHECK (budget_max IS NULL OR budget_min IS NULL OR budget_min <= budget_max);

ALTER TABLE interpretation_requests 
    ADD CONSTRAINT chk_requests_duration_positive 
    CHECK (estimated_duration_hours IS NULL OR estimated_duration_hours > 0);

ALTER TABLE interpretation_requests 
    ADD CONSTRAINT chk_requests_different_languages 
    CHECK (source_language_id != target_language_id);

-- 프로젝트 테이블 제약조건
ALTER TABLE projects 
    ADD CONSTRAINT chk_projects_datetime_range 
    CHECK (end_datetime IS NULL OR start_datetime IS NULL OR start_datetime <= end_datetime);

ALTER TABLE projects 
    ADD CONSTRAINT chk_projects_actual_datetime_range 
    CHECK (actual_end_datetime IS NULL OR actual_start_datetime IS NULL OR actual_start_datetime <= actual_end_datetime);

ALTER TABLE projects 
    ADD CONSTRAINT chk_projects_agreed_rate_positive 
    CHECK (agreed_rate IS NULL OR agreed_rate > 0);

-- 매칭 테이블 제약조건
ALTER TABLE matches 
    ADD CONSTRAINT chk_matches_overall_score_range 
    CHECK (overall_score >= 0.00 AND overall_score <= 100.00);

-- 각종 점수 필드들도 0-100 범위로 제한
ALTER TABLE matches 
    ADD CONSTRAINT chk_matches_score_ranges 
    CHECK (
        (language_score IS NULL OR (language_score >= 0.00 AND language_score <= 100.00)) AND
        (specialty_score IS NULL OR (specialty_score >= 0.00 AND specialty_score <= 100.00)) AND
        (experience_score IS NULL OR (experience_score >= 0.00 AND experience_score <= 100.00)) AND
        (availability_score IS NULL OR (availability_score >= 0.00 AND availability_score <= 100.00)) AND
        (location_score IS NULL OR (location_score >= 0.00 AND location_score <= 100.00)) AND
        (price_score IS NULL OR (price_score >= 0.00 AND price_score <= 100.00))
    );

-- 고유 제약조건들
ALTER TABLE clients 
    ADD CONSTRAINT uq_clients_email UNIQUE (email);

ALTER TABLE interpreters 
    ADD CONSTRAINT uq_interpreters_email UNIQUE (email);

-- 특정 상태에서만 허용되는 값들에 대한 제약조건
ALTER TABLE interpretation_requests 
    ADD CONSTRAINT chk_requests_matching_score_when_matched 
    CHECK (
        (status NOT IN ('matched', 'confirmed') OR matching_score IS NOT NULL)
    );

-- Row Level Security (RLS) 설정 준비
-- 실제 운영에서는 사용자 역할에 따라 데이터 접근을 제한
-- ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE interpreters ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE interpretation_requests ENABLE ROW LEVEL SECURITY;

-- 감사 로그를 위한 히스토리 테이블 생성 (선택사항)
CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(50) NOT NULL,
    operation VARCHAR(10) NOT NULL CHECK (operation IN ('INSERT', 'UPDATE', 'DELETE')),
    record_id UUID NOT NULL,
    old_values JSONB,
    new_values JSONB,
    user_id UUID,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_table_operation ON audit_logs(table_name, operation);
CREATE INDEX idx_audit_logs_record_id ON audit_logs(record_id);
CREATE INDEX idx_audit_logs_created_at ON audit_logs(created_at DESC);