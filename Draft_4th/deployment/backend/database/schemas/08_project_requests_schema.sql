-- Project Requests Schema
-- 프로젝트 요청 정보 테이블들을 생성합니다.

SET search_path TO communilab, public;

-- 프로젝트 요청 기본 정보 테이블
CREATE TABLE IF NOT EXISTS project_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    
    -- 기본 프로젝트 정보
    event_type VARCHAR(100) NOT NULL,
    event_name VARCHAR(200),
    event_date DATE,
    required_people INTEGER DEFAULT 0,
    standby_time VARCHAR(50),
    additional_requests TEXT,
    
    -- 메타데이터
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'in_review', 'approved', 'rejected', 'completed')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 기존 테이블에도 event_name 컬럼을 보장
ALTER TABLE project_requests
    ADD COLUMN IF NOT EXISTS event_name VARCHAR(200);

-- 기존 테이블에도 event_date 컬럼을 보장
ALTER TABLE project_requests
    ADD COLUMN IF NOT EXISTS event_date DATE;

-- 통역 종류 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_request_interpretation_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_request_id UUID NOT NULL REFERENCES project_requests(id) ON DELETE CASCADE,
    interpretation_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 언어 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_request_languages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_request_id UUID NOT NULL REFERENCES project_requests(id) ON DELETE CASCADE,
    language VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 산업분야 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_request_industries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_request_id UUID NOT NULL REFERENCES project_requests(id) ON DELETE CASCADE,
    industry VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 평가 우선순위 테이블
CREATE TABLE IF NOT EXISTS project_request_priorities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_request_id UUID NOT NULL REFERENCES project_requests(id) ON DELETE CASCADE,
    priority_item VARCHAR(200) NOT NULL,
    priority_order INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 요구사항 테이블
CREATE TABLE IF NOT EXISTS project_request_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_request_id UUID NOT NULL REFERENCES project_requests(id) ON DELETE CASCADE,
    experience_level VARCHAR(50),
    daily_work_hours VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 인덱스 생성
CREATE INDEX IF NOT EXISTS idx_project_requests_client_id ON project_requests(client_id);
CREATE INDEX IF NOT EXISTS idx_project_requests_status ON project_requests(status);
CREATE INDEX IF NOT EXISTS idx_project_requests_event_date ON project_requests(event_date);
CREATE INDEX IF NOT EXISTS idx_project_requests_created_at ON project_requests(created_at);

CREATE INDEX IF NOT EXISTS idx_project_request_interpretation_types_project_id ON project_request_interpretation_types(project_request_id);
CREATE INDEX IF NOT EXISTS idx_project_request_languages_project_id ON project_request_languages(project_request_id);
CREATE INDEX IF NOT EXISTS idx_project_request_industries_project_id ON project_request_industries(project_request_id);
CREATE INDEX IF NOT EXISTS idx_project_request_priorities_project_id ON project_request_priorities(project_request_id);
CREATE INDEX IF NOT EXISTS idx_project_request_requirements_project_id ON project_request_requirements(project_request_id);

-- 트리거 생성 (updated_at 자동 업데이트)
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_project_requests_updated_at 
    BEFORE UPDATE ON project_requests 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_project_request_requirements_updated_at 
    BEFORE UPDATE ON project_request_requirements 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 프로젝트 요청 상세 정보를 위한 뷰
CREATE OR REPLACE VIEW project_request_details AS
SELECT 
    pr.id,
    pr.client_id,
    c.name as client_name,
    c.email as client_email,
    c.company_name,
    pr.event_type,
    pr.event_name,
    pr.event_date,
    pr.required_people,
    pr.standby_time,
    pr.additional_requests,
    prr.experience_level,
    prr.daily_work_hours,
    pr.status,
    pr.created_at,
    pr.updated_at,
    
    -- 통역 종류들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(interpretation_type) 
         FROM project_request_interpretation_types 
         WHERE project_request_id = pr.id), 
        '[]'::json
    ) as interpretation_types,
    
    -- 언어들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(language) 
         FROM project_request_languages 
         WHERE project_request_id = pr.id), 
        '[]'::json
    ) as languages,
    
    -- 산업분야들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(industry) 
         FROM project_request_industries 
         WHERE project_request_id = pr.id), 
        '[]'::json
    ) as industries,
    
    -- 우선순위들 (순서대로 정렬된 JSON 배열)
    COALESCE(
        (SELECT json_agg(priority_item ORDER BY priority_order) 
         FROM project_request_priorities 
         WHERE project_request_id = pr.id), 
        '[]'::json
    ) as priorities

FROM project_requests pr
LEFT JOIN clients c ON pr.client_id = c.id
LEFT JOIN project_request_requirements prr ON pr.id = prr.project_request_id;

-- 프로젝트 요청 통계를 위한 뷰
CREATE OR REPLACE VIEW project_request_statistics AS
SELECT 
    COUNT(*) as total_requests,
    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_requests,
    COUNT(CASE WHEN status = 'in_review' THEN 1 END) as in_review_requests,
    COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved_requests,
    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_requests,
    COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as requests_this_week,
    COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as requests_this_month
FROM project_requests;

-- 샘플 데이터 삽입용 함수
CREATE OR REPLACE FUNCTION insert_sample_project_request_data()
RETURNS VOID AS $$
DECLARE
    sample_client_id UUID;
    sample_request_id UUID;
BEGIN
    -- 첫 번째 클라이언트 ID 가져오기
    SELECT id INTO sample_client_id FROM clients LIMIT 1;
    
    IF sample_client_id IS NOT NULL THEN
        -- 샘플 프로젝트 요청 생성
        INSERT INTO project_requests (
            client_id, event_type, event_name, event_date, required_people, 
            standby_time, additional_requests
        ) VALUES (
            sample_client_id, 
            '국제회의', 
            '국제 회의 통번역',
            CURRENT_DATE + INTERVAL '30 days',
            2,
            '1시간 전',
            '전문 용어가 많은 기술 회의입니다. 사전 자료 검토가 필요합니다.'
        ) RETURNING id INTO sample_request_id;
        
        -- 관련 데이터 삽입
        INSERT INTO project_request_interpretation_types (project_request_id, interpretation_type)
        VALUES 
            (sample_request_id, '순차통역'),
            (sample_request_id, '동시통역');
            
        INSERT INTO project_request_languages (project_request_id, language)
        VALUES 
            (sample_request_id, '영어'),
            (sample_request_id, '중국어');
            
        INSERT INTO project_request_industries (project_request_id, industry)
        VALUES 
            (sample_request_id, 'IT/기술/통신'),
            (sample_request_id, '반도체/디스플레이/전자');
            
        INSERT INTO project_request_priorities (project_request_id, priority_item, priority_order)
        VALUES 
            (sample_request_id, '전문성(Expertise) : 주제 지식 및 전문 용어 이해도', 1),
            (sample_request_id, '정확성(Accuracy) : 의미 전달 충실도, 발화 명료성', 2),
            (sample_request_id, '경력(Experience) : 주요 프로젝트 수행 경험', 3);
            
        INSERT INTO project_request_requirements (project_request_id, experience_level, daily_work_hours)
        VALUES (sample_request_id, '5년~10년', '6시간(하루)');
        
        RAISE NOTICE '샘플 프로젝트 요청 데이터가 성공적으로 생성되었습니다.';
    ELSE
        RAISE NOTICE '클라이언트 데이터가 없어 샘플 프로젝트 요청을 생성할 수 없습니다.';
    END IF;
END;
$$ LANGUAGE plpgsql;

-- 권한 설정
GRANT SELECT, INSERT, UPDATE, DELETE ON project_requests TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_request_interpretation_types TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_request_languages TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_request_industries TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_request_priorities TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_request_requirements TO dbadmin;
GRANT SELECT ON project_request_details TO dbadmin;
GRANT SELECT ON project_request_statistics TO dbadmin;

-- 시퀀스 권한 (UUID 사용하므로 필요없지만 안전을 위해)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA communilab TO dbadmin;
