-- Projects Schema
-- 프로젝트 정보 테이블들을 생성합니다.

SET search_path TO communilab, public;

-- 프로젝트 기본 정보 테이블
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_id UUID NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    
    -- 기본 프로젝트 정보
    event_type VARCHAR(100) NOT NULL,
    event_date DATE,
    required_people INTEGER DEFAULT 0,
    standby_time VARCHAR(50),
    additional_requests TEXT,
    
    -- 메타데이터
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'in_review', 'approved', 'rejected', 'completed')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 기존 테이블에도 event_date 컬럼을 보장
ALTER TABLE projects
    ADD COLUMN IF NOT EXISTS event_date DATE;

-- 신규 스키마에서 사용하는 주요 컬럼 보강
ALTER TABLE projects
    ADD COLUMN IF NOT EXISTS event_type VARCHAR(100);

ALTER TABLE projects
    ADD COLUMN IF NOT EXISTS required_people INTEGER DEFAULT 0;

ALTER TABLE projects
    ADD COLUMN IF NOT EXISTS standby_time VARCHAR(50);

ALTER TABLE projects
    ADD COLUMN IF NOT EXISTS additional_requests TEXT;

-- event_type이 비어 있으면 기본값으로 채우고 NOT NULL 규칙 유지
ALTER TABLE projects
    ALTER COLUMN event_type SET DEFAULT '미정';

UPDATE projects
SET event_type = COALESCE(event_type, '미정');

ALTER TABLE projects
    ALTER COLUMN event_type SET NOT NULL;

-- 통역 종류 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_interpretation_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    interpretation_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 언어 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_languages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    language VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 산업분야 테이블 (Many-to-Many)
CREATE TABLE IF NOT EXISTS project_industries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    industry VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 평가 우선순위 테이블
CREATE TABLE IF NOT EXISTS project_priorities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    priority_item VARCHAR(200) NOT NULL,
    priority_order INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 프로젝트 요구사항 테이블
CREATE TABLE IF NOT EXISTS project_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    experience_level VARCHAR(50),
    daily_work_hours VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 인덱스 생성
CREATE INDEX IF NOT EXISTS idx_projects_client_id ON projects(client_id);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_event_date ON projects(event_date);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at);

CREATE INDEX IF NOT EXISTS idx_project_interpretation_types_project_id ON project_interpretation_types(project_id);
CREATE INDEX IF NOT EXISTS idx_project_languages_project_id ON project_languages(project_id);
CREATE INDEX IF NOT EXISTS idx_project_industries_project_id ON project_industries(project_id);
CREATE INDEX IF NOT EXISTS idx_project_priorities_project_id ON project_priorities(project_id);
CREATE INDEX IF NOT EXISTS idx_project_requirements_project_id ON project_requirements(project_id);

-- 트리거 생성 (updated_at 자동 업데이트)
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_projects_updated_at 
    BEFORE UPDATE ON projects 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_project_requirements_updated_at 
    BEFORE UPDATE ON project_requirements 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 프로젝트 상세 정보를 위한 뷰
CREATE OR REPLACE VIEW project_details AS
SELECT 
    p.id,
    p.client_id,
    c.name as client_name,
    c.email as client_email,
    c.company_name,
    p.event_type,
    p.event_date,
    p.required_people,
    p.standby_time,
    p.additional_requests,
    pr.experience_level,
    pr.daily_work_hours,
    p.status,
    p.created_at,
    p.updated_at,
    
    -- 통역 종류들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(interpretation_type) 
         FROM project_interpretation_types 
         WHERE project_id = p.id), 
        '[]'::json
    ) as interpretation_types,
    
    -- 언어들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(language) 
         FROM project_languages 
         WHERE project_id = p.id), 
        '[]'::json
    ) as languages,
    
    -- 산업분야들 (JSON 배열)
    COALESCE(
        (SELECT json_agg(industry) 
         FROM project_industries 
         WHERE project_id = p.id), 
        '[]'::json
    ) as industries,
    
    -- 우선순위들 (순서대로 정렬된 JSON 배열)
    COALESCE(
        (SELECT json_agg(priority_item ORDER BY priority_order) 
         FROM project_priorities 
         WHERE project_id = p.id), 
        '[]'::json
    ) as priorities

FROM projects p
LEFT JOIN clients c ON p.client_id = c.id
LEFT JOIN project_requirements pr ON p.id = pr.project_id;

-- 프로젝트 통계를 위한 뷰
CREATE OR REPLACE VIEW project_statistics AS
SELECT 
    COUNT(*) as total_projects,
    COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_projects,
    COUNT(CASE WHEN status = 'in_review' THEN 1 END) as in_review_projects,
    COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved_projects,
    COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_projects,
    COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as projects_this_week,
    COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as projects_this_month
FROM projects;

-- 샘플 데이터 삽입용 함수
CREATE OR REPLACE FUNCTION insert_sample_project_data()
RETURNS VOID AS $$
DECLARE
    sample_client_id UUID;
    sample_project_id UUID;
BEGIN
    -- 첫 번째 클라이언트 ID 가져오기
    SELECT id INTO sample_client_id FROM clients LIMIT 1;
    
    IF sample_client_id IS NOT NULL THEN
        -- 샘플 프로젝트 생성
        INSERT INTO projects (
            client_id, event_type, event_date, required_people, 
            standby_time, additional_requests
        ) VALUES (
            sample_client_id, 
            '국제회의', 
            CURRENT_DATE + INTERVAL '30 days',
            2,
            '1시간 전',
            '전문 용어가 많은 기술 회의입니다. 사전 자료 검토가 필요합니다.'
        ) RETURNING id INTO sample_project_id;
        
        -- 관련 데이터 삽입
        INSERT INTO project_interpretation_types (project_id, interpretation_type)
        VALUES 
            (sample_project_id, '순차통역'),
            (sample_project_id, '동시통역');
            
        INSERT INTO project_languages (project_id, language)
        VALUES 
            (sample_project_id, '영어'),
            (sample_project_id, '중국어');
            
        INSERT INTO project_industries (project_id, industry)
        VALUES 
            (sample_project_id, 'IT/기술/통신'),
            (sample_project_id, '반도체/디스플레이/전자');
            
        INSERT INTO project_priorities (project_id, priority_item, priority_order)
        VALUES 
            (sample_project_id, '전문성(Expertise) : 주제 지식 및 전문 용어 이해도', 1),
            (sample_project_id, '정확성(Accuracy) : 의미 전달 충실도, 발화 명료성', 2),
            (sample_project_id, '경력(Experience) : 주요 프로젝트 수행 경험', 3);
            
        INSERT INTO project_requirements (project_id, experience_level, daily_work_hours)
        VALUES (sample_project_id, '5년~10년', '6시간(하루)');
        
        RAISE NOTICE '샘플 프로젝트 데이터가 성공적으로 생성되었습니다.';
    ELSE
        RAISE NOTICE '클라이언트 데이터가 없어 샘플 프로젝트를 생성할 수 없습니다.';
    END IF;
END;
$$ LANGUAGE plpgsql;

-- 권한 설정
GRANT SELECT, INSERT, UPDATE, DELETE ON projects TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_interpretation_types TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_languages TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_industries TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_priorities TO dbadmin;
GRANT SELECT, INSERT, UPDATE, DELETE ON project_requirements TO dbadmin;
GRANT SELECT ON project_details TO dbadmin;
GRANT SELECT ON project_statistics TO dbadmin;

-- 시퀀스 권한 (UUID 사용하므로 필요없지만 안전을 위해)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO dbadmin;
