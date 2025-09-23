const express = require('express');
const { pool } = require('../config/database');
const router = express.Router();

// 프로젝트 요청 뷰 생성
router.post('/create-views', async (req, res) => {
  try {
    const client = await pool.connect();
    
    try {
      await client.query('BEGIN');
      await client.query('SET search_path TO communilab, public');

      // project_request_details 뷰 생성
      await client.query(`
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
        LEFT JOIN project_request_requirements prr ON pr.id = prr.project_request_id
      `);

      // project_request_statistics 뷰 생성
      await client.query(`
        CREATE OR REPLACE VIEW project_request_statistics AS
        SELECT 
            COUNT(*) as total_requests,
            COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending_requests,
            COUNT(CASE WHEN status = 'in_review' THEN 1 END) as in_review_requests,
            COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved_requests,
            COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed_requests,
            COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as requests_this_week,
            COUNT(CASE WHEN created_at >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as requests_this_month
        FROM project_requests
      `);

      await client.query('COMMIT');

      res.json({
        success: true,
        message: '뷰가 성공적으로 생성되었습니다.'
      });

    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }

  } catch (error) {
    console.error('뷰 생성 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '뷰 생성 중 오류가 발생했습니다.'
    });
  }
});

module.exports = router;
