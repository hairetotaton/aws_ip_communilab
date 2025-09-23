const express = require('express');
const Joi = require('joi');
const { pool, query, transaction } = require('../config/database');

const router = express.Router();

// 프로젝트 요청 생성 스키마
const projectRequestSchema = Joi.object({
  clientId: Joi.string().uuid().required(),
  eventType: Joi.string().max(100).required(),
  eventName: Joi.string().max(200).allow('', null),
  eventDate: Joi.date().iso().optional(),
  requiredPeople: Joi.number().integer().min(0).max(50).default(0),
  interpretationTypes: Joi.array().items(Joi.string().max(50)).optional(),
  languages: Joi.array().items(Joi.string().max(50)).optional(),
  industries: Joi.array().items(Joi.string().max(100)).max(3).optional(),
  experienceLevel: Joi.string().max(50).optional(),
  dailyWorkHours: Joi.string().max(50).optional(),
  standbyTime: Joi.string().max(50).optional(),
  priorities: Joi.array().items(Joi.string().max(200)).optional(),
  additionalRequests: Joi.string().allow('').optional()
});

// 프로젝트 요청 목록 조회 스키마
const getProjectRequestsSchema = Joi.object({
  page: Joi.number().integer().min(1).default(1),
  limit: Joi.number().integer().min(1).max(100).default(10),
  status: Joi.string().valid('pending', 'in_review', 'approved', 'rejected', 'completed').optional(),
  clientId: Joi.string().uuid().optional(),
  search: Joi.string().max(100).optional()
});

// 프로젝트 요청 생성
router.post('/', async (req, res) => {
  try {
    // 입력 데이터 검증
    const { error, value } = projectRequestSchema.validate(req.body);
    if (error) {
      return res.status(400).json({
        success: false,
        error: '입력 데이터 오류',
        message: error.details[0].message,
        field: error.details[0].path[0]
      });
    }

    const client = await pool.connect();
    
    try {
      await client.query('BEGIN');
      await client.query('SET search_path TO communilab, public');

      // 클라이언트 존재 확인
      const clientCheck = await client.query(
        'SELECT id FROM clients WHERE id = $1',
        [value.clientId]
      );

      if (clientCheck.rows.length === 0) {
        await client.query('ROLLBACK');
        return res.status(404).json({
          success: false,
          error: '클라이언트 없음',
          message: '존재하지 않는 클라이언트입니다.'
        });
      }

      // 프로젝트 요청 생성
      const projectRequestResult = await client.query(`
        INSERT INTO project_requests (
          client_id, event_type, event_name, event_date, required_people, 
          standby_time, additional_requests
        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
      `, [
        value.clientId,
        value.eventType,
        value.eventName || null,
        value.eventDate || null,
        value.requiredPeople,
        value.standbyTime || null,
        value.additionalRequests || null
      ]);

      const projectRequestId = projectRequestResult.rows[0].id;

      // 통역 종류 삽입
      if (value.interpretationTypes && value.interpretationTypes.length > 0) {
        for (const type of value.interpretationTypes) {
          await client.query(`
            INSERT INTO project_request_interpretation_types (project_request_id, interpretation_type)
            VALUES ($1, $2)
          `, [projectRequestId, type]);
        }
      }

      // 언어 삽입
      if (value.languages && value.languages.length > 0) {
        for (const language of value.languages) {
          await client.query(`
            INSERT INTO project_request_languages (project_request_id, language)
            VALUES ($1, $2)
          `, [projectRequestId, language]);
        }
      }

      // 산업분야 삽입
      if (value.industries && value.industries.length > 0) {
        for (const industry of value.industries) {
          await client.query(`
            INSERT INTO project_request_industries (project_request_id, industry)
            VALUES ($1, $2)
          `, [projectRequestId, industry]);
        }
      }

      // 우선순위 삽입
      if (value.priorities && value.priorities.length > 0) {
        for (let i = 0; i < value.priorities.length; i++) {
          await client.query(`
            INSERT INTO project_request_priorities (project_request_id, priority_item, priority_order)
            VALUES ($1, $2, $3)
          `, [projectRequestId, value.priorities[i], i + 1]);
        }
      }

      // 요구사항 삽입
      if (value.experienceLevel || value.dailyWorkHours) {
        await client.query(`
          INSERT INTO project_request_requirements (project_request_id, experience_level, daily_work_hours)
          VALUES ($1, $2, $3)
        `, [projectRequestId, value.experienceLevel || null, value.dailyWorkHours || null]);
      }

      await client.query('COMMIT');

      // 생성된 프로젝트 요청 상세 정보 조회
      const detailResult = await client.query(`
        SELECT * FROM project_request_details WHERE id = $1
      `, [projectRequestId]);

      res.status(201).json({
        success: true,
        message: '프로젝트 요청이 성공적으로 등록되었습니다.',
        data: detailResult.rows[0]
      });

    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }

  } catch (error) {
    console.error('프로젝트 요청 생성 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '프로젝트 요청 등록 중 오류가 발생했습니다.'
    });
  }
});

// 프로젝트 요청 목록 조회
router.get('/', async (req, res) => {
  try {
    // 쿼리 파라미터 검증
    const { error, value } = getProjectRequestsSchema.validate(req.query);
    if (error) {
      return res.status(400).json({
        success: false,
        error: '쿼리 파라미터 오류',
        message: error.details[0].message
      });
    }

    const { page, limit, status, clientId, search } = value;
    const offset = (page - 1) * limit;

    // WHERE 절 구성
    const whereClauses = [];
    const queryParams = [];
    let paramIndex = 1;

    if (status) {
      whereClauses.push(`status = $${paramIndex}`);
      queryParams.push(status);
      paramIndex++;
    }

    if (clientId) {
      whereClauses.push(`client_id = $${paramIndex}`);
      queryParams.push(clientId);
      paramIndex++;
    }

    if (search) {
      whereClauses.push(`(
        client_name ILIKE $${paramIndex} OR 
        client_email ILIKE $${paramIndex} OR 
        company_name ILIKE $${paramIndex} OR
        event_type ILIKE $${paramIndex}
      )`);
      queryParams.push(`%${search}%`);
      paramIndex++;
    }

    const whereClause = whereClauses.length > 0 ? `WHERE ${whereClauses.join(' AND ')}` : '';

    // 총 개수 조회
    const client = await pool.connect();
    try {
      await client.query('SET search_path TO communilab, public');
      
      const countResult = await client.query(`
        SELECT COUNT(*) as total_count FROM project_request_details ${whereClause}
      `, queryParams);

      const totalCount = countResult.rows.length > 0 ? 
        parseInt(countResult.rows[0].total_count) : 0;
      const totalPages = Math.ceil(totalCount / limit);

      // 데이터 조회
      queryParams.push(limit, offset);
      const dataResult = await client.query(`
        SELECT * FROM project_request_details 
        ${whereClause}
        ORDER BY created_at DESC
        LIMIT $${paramIndex} OFFSET $${paramIndex + 1}
      `, queryParams);

      res.json({
        success: true,
        data: dataResult.rows,
        pagination: {
          page,
          limit,
          totalCount,
          totalPages
        }
      });

    } finally {
      client.release();
    }

  } catch (error) {
    console.error('프로젝트 요청 목록 조회 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '프로젝트 요청 목록 조회 중 오류가 발생했습니다.'
    });
  }
});

// 특정 프로젝트 요청 조회
router.get('/:id', async (req, res) => {
  try {
    const { id } = req.params;

    // UUID 형식 검증
    if (!/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(id)) {
      return res.status(400).json({
        success: false,
        error: '잘못된 ID 형식',
        message: '올바른 UUID 형식이 아닙니다.'
      });
    }

    const result = await pool.query(`
      SET search_path TO communilab, public;
      SELECT * FROM project_request_details WHERE id = $1
    `, [id]);

    if (result.rows.length === 0) {
      return res.status(404).json({
        success: false,
        error: '프로젝트 요청 없음',
        message: '존재하지 않는 프로젝트 요청입니다.'
      });
    }

    res.json({
      success: true,
      data: result.rows[0]
    });

  } catch (error) {
    console.error('프로젝트 요청 조회 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '프로젝트 요청 조회 중 오류가 발생했습니다.'
    });
  }
});

// 프로젝트 요청 상태 업데이트
router.patch('/:id/status', async (req, res) => {
  try {
    const { id } = req.params;
    const { status } = req.body;

    // 입력 검증
    if (!['pending', 'in_review', 'approved', 'rejected', 'completed'].includes(status)) {
      return res.status(400).json({
        success: false,
        error: '잘못된 상태값',
        message: '올바른 상태값이 아닙니다.'
      });
    }

    // UUID 형식 검증
    if (!/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(id)) {
      return res.status(400).json({
        success: false,
        error: '잘못된 ID 형식',
        message: '올바른 UUID 형식이 아닙니다.'
      });
    }

    const result = await pool.query(`
      SET search_path TO communilab, public;
      UPDATE project_requests 
      SET status = $1, updated_at = CURRENT_TIMESTAMP 
      WHERE id = $2 
      RETURNING *
    `, [status, id]);

    if (result.rows.length === 0) {
      return res.status(404).json({
        success: false,
        error: '프로젝트 요청 없음',
        message: '존재하지 않는 프로젝트 요청입니다.'
      });
    }

    res.json({
      success: true,
      message: '프로젝트 요청 상태가 업데이트되었습니다.',
      data: result.rows[0]
    });

  } catch (error) {
    console.error('프로젝트 요청 상태 업데이트 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '프로젝트 요청 상태 업데이트 중 오류가 발생했습니다.'
    });
  }
});

// 프로젝트 요청 통계 조회
router.get('/stats/summary', async (req, res) => {
  try {
    const client = await pool.connect();
    try {
      await client.query('SET search_path TO communilab, public');
      
      const result = await client.query(`
        SELECT * FROM project_request_statistics
      `);

      res.json({
        success: true,
        data: result.rows.length > 0 ? result.rows[0] : {
          total_requests: 0,
          pending_requests: 0,
          in_review_requests: 0,
          approved_requests: 0,
          completed_requests: 0,
          requests_this_week: 0,
          requests_this_month: 0
        }
      });
    } finally {
      client.release();
    }

  } catch (error) {
    console.error('프로젝트 요청 통계 조회 오류:', error);
    res.status(500).json({
      success: false,
      error: '서버 오류',
      message: '프로젝트 요청 통계 조회 중 오류가 발생했습니다.'
    });
  }
});

module.exports = router;
