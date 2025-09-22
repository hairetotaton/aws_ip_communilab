-- ==========================================
-- 비즈니스 로직 테이블들
-- ==========================================

SET search_path TO communilab, public;

-- 통역 요청 테이블
CREATE TABLE interpretation_requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 요청자 정보
    client_id UUID NOT NULL REFERENCES clients(id),
    
    -- 프로젝트 기본 정보
    title VARCHAR(200) NOT NULL,
    description TEXT,
    project_type_id INTEGER REFERENCES project_types(id),
    
    -- 언어 요구사항
    source_language_id INTEGER NOT NULL REFERENCES languages(id),
    target_language_id INTEGER NOT NULL REFERENCES languages(id),
    
    -- 전문분야 요구사항
    required_specialties INTEGER[] DEFAULT '{}', -- specialty_id 배열
    
    -- 일정 및 위치
    preferred_start_date DATE,
    preferred_end_date DATE,
    estimated_duration_hours DECIMAL(5,2),
    location_id INTEGER REFERENCES locations(id),
    is_remote BOOLEAN DEFAULT false,
    
    -- 예산 정보
    budget_min DECIMAL(10,2),
    budget_max DECIMAL(10,2),
    budget_currency VARCHAR(3) DEFAULT 'KRW',
    
    -- 추가 요구사항
    interpreter_gender_preference VARCHAR(10), -- male, female, no_preference
    interpreter_experience_min_years INTEGER DEFAULT 0,
    special_requirements TEXT,
    urgency_level INTEGER CHECK (urgency_level BETWEEN 1 AND 5) DEFAULT 3,
    
    -- 상태 관리
    status VARCHAR(20) DEFAULT 'draft' CHECK (status IN 
        ('draft', 'submitted', 'matching', 'matched', 'confirmed', 'in_progress', 'completed', 'cancelled')),
    
    -- AI 매칭 관련
    ai_analysis_result JSONB,
    matching_score DECIMAL(5,2),
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID
);

-- 프로젝트 테이블 (실제 진행되는 통역 프로젝트)
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 연결 정보
    request_id UUID NOT NULL REFERENCES interpretation_requests(id),
    client_id UUID NOT NULL REFERENCES clients(id),
    interpreter_id UUID NOT NULL REFERENCES interpreters(id),
    
    -- 프로젝트 정보
    title VARCHAR(200) NOT NULL,
    description TEXT,
    
    -- 일정 정보
    start_datetime TIMESTAMP,
    end_datetime TIMESTAMP,
    actual_start_datetime TIMESTAMP,
    actual_end_datetime TIMESTAMP,
    
    -- 재정 정보
    agreed_rate DECIMAL(10,2),
    currency VARCHAR(3) DEFAULT 'KRW',
    total_amount DECIMAL(10,2),
    payment_status VARCHAR(20) DEFAULT 'pending' CHECK (payment_status IN 
        ('pending', 'partial', 'completed', 'refunded')),
    
    -- 상태 관리
    status VARCHAR(20) DEFAULT 'confirmed' CHECK (status IN 
        ('confirmed', 'preparation', 'in_progress', 'paused', 'completed', 'cancelled')),
    
    -- 결과 정보
    completion_notes TEXT,
    client_satisfaction_score INTEGER CHECK (client_satisfaction_score BETWEEN 1 AND 5),
    interpreter_feedback TEXT,
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID
);

-- AI 매칭 결과 테이블
CREATE TABLE matches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 연결 정보
    request_id UUID NOT NULL REFERENCES interpretation_requests(id),
    interpreter_id UUID NOT NULL REFERENCES interpreters(id),
    
    -- 매칭 점수
    overall_score DECIMAL(5,2) NOT NULL,
    language_score DECIMAL(5,2),
    specialty_score DECIMAL(5,2),
    experience_score DECIMAL(5,2),
    availability_score DECIMAL(5,2),
    location_score DECIMAL(5,2),
    price_score DECIMAL(5,2),
    
    -- AI 분석 결과
    ai_analysis JSONB,
    match_reasoning TEXT,
    
    -- 상태
    status VARCHAR(20) DEFAULT 'suggested' CHECK (status IN 
        ('suggested', 'viewed', 'contacted', 'accepted', 'rejected')),
    
    -- 응답 정보
    interpreter_response VARCHAR(20), -- interested, not_available, declined
    interpreter_response_note TEXT,
    client_decision VARCHAR(20), -- interested, not_suitable, selected
    client_decision_note TEXT,
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 평가 시스템 테이블
CREATE TABLE evaluations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 연결 정보
    project_id UUID NOT NULL REFERENCES projects(id),
    evaluator_type VARCHAR(20) NOT NULL CHECK (evaluator_type IN ('client', 'interpreter', 'system')),
    evaluator_id UUID, -- client_id 또는 interpreter_id
    
    -- 평가 점수
    overall_rating INTEGER CHECK (overall_rating BETWEEN 1 AND 5),
    communication_score INTEGER CHECK (communication_score BETWEEN 1 AND 5),
    professionalism_score INTEGER CHECK (professionalism_score BETWEEN 1 AND 5),
    technical_accuracy_score INTEGER CHECK (technical_accuracy_score BETWEEN 1 AND 5),
    timeliness_score INTEGER CHECK (timeliness_score BETWEEN 1 AND 5),
    
    -- 세부 평가
    positive_feedback TEXT,
    improvement_suggestions TEXT,
    would_recommend BOOLEAN,
    
    -- 시스템 자동 평가 (AI 기반)
    system_metrics JSONB, -- 자동 수집된 메트릭
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 인덱스 생성
CREATE INDEX idx_requests_client ON interpretation_requests(client_id);
CREATE INDEX idx_requests_status ON interpretation_requests(status);
CREATE INDEX idx_requests_languages ON interpretation_requests(source_language_id, target_language_id);
CREATE INDEX idx_requests_dates ON interpretation_requests(preferred_start_date, preferred_end_date);
CREATE INDEX idx_requests_created_at ON interpretation_requests(created_at);

CREATE INDEX idx_projects_client ON projects(client_id);
CREATE INDEX idx_projects_interpreter ON projects(interpreter_id);
CREATE INDEX idx_projects_status ON projects(status);
CREATE INDEX idx_projects_dates ON projects(start_datetime, end_datetime);

CREATE INDEX idx_matches_request ON matches(request_id);
CREATE INDEX idx_matches_interpreter ON matches(interpreter_id);
CREATE INDEX idx_matches_score ON matches(overall_score DESC);
CREATE INDEX idx_matches_status ON matches(status);

CREATE INDEX idx_evaluations_project ON evaluations(project_id);
CREATE INDEX idx_evaluations_evaluator ON evaluations(evaluator_type, evaluator_id);
CREATE INDEX idx_evaluations_rating ON evaluations(overall_rating);

-- 업데이트 트리거 설정
CREATE TRIGGER update_interpretation_requests_updated_at BEFORE UPDATE ON interpretation_requests
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_matches_updated_at BEFORE UPDATE ON matches
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_evaluations_updated_at BEFORE UPDATE ON evaluations
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();