-- ==========================================
-- 뷰, 프로시저, 최적화
-- ==========================================

SET search_path TO communilab, public;

-- 의뢰인 요약 뷰
CREATE VIEW v_client_summary AS
SELECT 
    c.id,
    c.name,
    c.email,
    c.company_name,
    c.job_title,
    c.status,
    l.name_ko as preferred_language,
    loc.name_ko as location,
    c.created_at,
    COUNT(ir.id) as total_requests,
    COUNT(CASE WHEN ir.status = 'completed' THEN 1 END) as completed_requests,
    AVG(e.overall_rating) as average_rating_given
FROM clients c
LEFT JOIN languages l ON c.preferred_language_id = l.id
LEFT JOIN locations loc ON c.location_id = loc.id
LEFT JOIN interpretation_requests ir ON c.id = ir.client_id
LEFT JOIN projects p ON ir.id = p.request_id
LEFT JOIN evaluations e ON p.id = e.project_id AND e.evaluator_type = 'client'
GROUP BY c.id, c.name, c.email, c.company_name, c.job_title, c.status, l.name_ko, loc.name_ko, c.created_at;

-- 통역사 요약 뷰
CREATE VIEW v_interpreter_summary AS
SELECT 
    i.id,
    i.name,
    i.email,
    i.experience_years,
    i.overall_rating,
    i.total_projects,
    i.success_rate,
    i.is_available,
    i.status,
    loc.name_ko as location,
    i.created_at,
    -- 언어 능력 (JSON 집계)
    COALESCE(
        JSON_AGG(
            JSON_BUILD_OBJECT(
                'language', l.name_ko, 
                'proficiency', il.proficiency_level,
                'is_native', il.is_native
            )
        ) FILTER (WHERE l.id IS NOT NULL), 
        '[]'::json
    ) as languages,
    -- 전문분야 (JSON 집계)
    COALESCE(
        JSON_AGG(
            JSON_BUILD_OBJECT(
                'specialty', s.name_ko,
                'experience_years', isp.experience_years,
                'proficiency', isp.proficiency_level
            )
        ) FILTER (WHERE s.id IS NOT NULL),
        '[]'::json
    ) as specialties
FROM interpreters i
LEFT JOIN locations loc ON i.location_id = loc.id
LEFT JOIN interpreter_languages il ON i.id = il.interpreter_id
LEFT JOIN languages l ON il.language_id = l.id
LEFT JOIN interpreter_specialties isp ON i.id = isp.interpreter_id
LEFT JOIN specialties s ON isp.specialty_id = s.id
GROUP BY i.id, i.name, i.email, i.experience_years, i.overall_rating, 
         i.total_projects, i.success_rate, i.is_available, i.status, loc.name_ko, i.created_at;

-- 매칭 추천 뷰 (AI 매칭용)
CREATE VIEW v_matching_candidates AS
SELECT 
    ir.id as request_id,
    ir.title as request_title,
    ir.client_id,
    c.name as client_name,
    ir.source_language_id,
    sl.name_ko as source_language,
    ir.target_language_id,
    tl.name_ko as target_language,
    ir.project_type_id,
    pt.name_ko as project_type,
    ir.required_specialties,
    ir.preferred_start_date,
    ir.estimated_duration_hours,
    ir.budget_min,
    ir.budget_max,
    ir.urgency_level,
    
    -- 후보 통역사 정보
    i.id as interpreter_id,
    i.name as interpreter_name,
    i.experience_years,
    i.overall_rating,
    i.total_projects,
    i.success_rate,
    i.is_available,
    
    -- 언어 매칭 점수 계산
    CASE 
        WHEN il_source.proficiency_level >= 4 AND il_target.proficiency_level >= 4 THEN 100
        WHEN il_source.proficiency_level >= 3 AND il_target.proficiency_level >= 3 THEN 80
        WHEN il_source.proficiency_level >= 2 AND il_target.proficiency_level >= 2 THEN 60
        ELSE 40
    END as language_match_score,
    
    -- 전문분야 매칭 여부
    CASE 
        WHEN ARRAY_LENGTH(ir.required_specialties, 1) IS NULL THEN 70 -- 특별 요구사항 없음
        WHEN EXISTS (
            SELECT 1 FROM interpreter_specialties isp 
            WHERE isp.interpreter_id = i.id 
            AND isp.specialty_id = ANY(ir.required_specialties)
            AND isp.proficiency_level >= 3
        ) THEN 100
        ELSE 30
    END as specialty_match_score

FROM interpretation_requests ir
JOIN clients c ON ir.client_id = c.id
JOIN languages sl ON ir.source_language_id = sl.id
JOIN languages tl ON ir.target_language_id = tl.id
LEFT JOIN project_types pt ON ir.project_type_id = pt.id
CROSS JOIN interpreters i
LEFT JOIN interpreter_languages il_source ON i.id = il_source.interpreter_id AND ir.source_language_id = il_source.language_id
LEFT JOIN interpreter_languages il_target ON i.id = il_target.interpreter_id AND ir.target_language_id = il_target.language_id
WHERE ir.status IN ('submitted', 'matching')
  AND i.status = 'active'
  AND i.is_available = true
  AND il_source.language_id IS NOT NULL 
  AND il_target.language_id IS NOT NULL;

-- 프로젝트 대시보드 뷰
CREATE VIEW v_project_dashboard AS
SELECT 
    p.id,
    p.title,
    p.status,
    p.start_datetime,
    p.end_datetime,
    p.total_amount,
    p.payment_status,
    c.name as client_name,
    c.company_name,
    i.name as interpreter_name,
    sl.name_ko as source_language,
    tl.name_ko as target_language,
    pt.name_ko as project_type,
    AVG(e.overall_rating) as average_evaluation_score,
    p.created_at
FROM projects p
JOIN clients c ON p.client_id = c.id
JOIN interpreters i ON p.interpreter_id = i.id
JOIN interpretation_requests ir ON p.request_id = ir.id
JOIN languages sl ON ir.source_language_id = sl.id
JOIN languages tl ON ir.target_language_id = tl.id
LEFT JOIN project_types pt ON ir.project_type_id = pt.id
LEFT JOIN evaluations e ON p.id = e.project_id
GROUP BY p.id, p.title, p.status, p.start_datetime, p.end_datetime, p.total_amount, 
         p.payment_status, c.name, c.company_name, i.name, sl.name_ko, tl.name_ko, 
         pt.name_ko, p.created_at;

-- 통역사 평가 업데이트 프로시저
CREATE OR REPLACE FUNCTION update_interpreter_rating(p_interpreter_id UUID)
RETURNS VOID AS $$
DECLARE
    avg_rating DECIMAL(3,2);
    project_count INTEGER;
    success_count INTEGER;
    success_percentage DECIMAL(5,2);
BEGIN
    -- 평균 평점 계산
    SELECT AVG(e.overall_rating), COUNT(DISTINCT p.id)
    INTO avg_rating, project_count
    FROM projects p
    JOIN evaluations e ON p.id = e.project_id
    WHERE p.interpreter_id = p_interpreter_id
      AND e.evaluator_type = 'client'
      AND e.overall_rating IS NOT NULL;
    
    -- 성공률 계산 (완료된 프로젝트 중 평점 4 이상)
    SELECT COUNT(*)
    INTO success_count
    FROM projects p
    JOIN evaluations e ON p.id = e.project_id
    WHERE p.interpreter_id = p_interpreter_id
      AND p.status = 'completed'
      AND e.evaluator_type = 'client'
      AND e.overall_rating >= 4;
    
    success_percentage := CASE 
        WHEN project_count > 0 THEN (success_count::DECIMAL / project_count) * 100
        ELSE 0
    END;
    
    -- 통역사 테이블 업데이트
    UPDATE interpreters 
    SET 
        overall_rating = COALESCE(avg_rating, 0.00),
        total_projects = COALESCE(project_count, 0),
        success_rate = success_percentage,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = p_interpreter_id;
END;
$$ LANGUAGE plpgsql;

-- 평가 후 자동으로 통역사 평점 업데이트 트리거
CREATE OR REPLACE FUNCTION trigger_update_interpreter_rating()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.evaluator_type = 'client' AND NEW.overall_rating IS NOT NULL THEN
        -- 프로젝트에서 통역사 ID 찾기
        DECLARE
            v_interpreter_id UUID;
        BEGIN
            SELECT interpreter_id INTO v_interpreter_id
            FROM projects 
            WHERE id = NEW.project_id;
            
            IF v_interpreter_id IS NOT NULL THEN
                PERFORM update_interpreter_rating(v_interpreter_id);
            END IF;
        END;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tr_evaluation_update_rating
    AFTER INSERT OR UPDATE ON evaluations
    FOR EACH ROW
    EXECUTE FUNCTION trigger_update_interpreter_rating();