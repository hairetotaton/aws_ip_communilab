const express = require('express');
const router = express.Router();
const { query } = require('../config/database');

/**
 * @route   POST /api/projects
 * @desc    Create a new project
 * @access  Public
 */
router.post('/', async (req, res) => {
  try {
    const { 
      clientId,
      eventType,
      eventDate,
      requiredPeople,
      interpretationTypes,
      languages,
      industries,
      experienceLevel,
      dailyWorkHours,
      standbyTime,
      priorities,
      additionalRequests 
    } = req.body;

    // Validate required fields
    if (!clientId) {
      return res.status(400).json({
        success: false,
        message: '클라이언트 정보가 필요합니다.'
      });
    }

    const normalizeWorkHours = (value) => {
      if (value === null || value === undefined || value === '') {
        return 8;
      }

      if (typeof value === 'number') {
        return value;
      }

      if (typeof value === 'string') {
        const numericMatch = value.match(/\d+/);
        if (numericMatch) {
          return Number(numericMatch[0]);
        }

        if (value.includes('반나절')) {
          return 4;
        }

        if (value.includes('이상')) {
          return 8;
        }
      }

      return 8;
    };

    const normalizeRequiredPeople = (value) => {
      if (value === null || value === undefined || value === '') {
        return 0;
      }

      if (typeof value === 'number') {
        return value;
      }

      if (typeof value === 'string') {
        const numericMatch = value.match(/\d+/);
        if (numericMatch) {
          return Number(numericMatch[0]);
        }
      }

      return 0;
    };

    // Start a transaction
    const { pool } = require('../config/database');
    const client = await pool.connect();
    
    try {
      await client.query('BEGIN');
      
      // Create project description with all the details
      const projectDescription = JSON.stringify({
        eventType: eventType || '미지정',
        eventDate: eventDate || null,
        requiredPeople: normalizeRequiredPeople(requiredPeople),
        interpretationTypes: interpretationTypes || [],
        languages: languages || [],
        industries: industries || [],
        experienceLevel: experienceLevel || null,
        dailyWorkHours: dailyWorkHours || null,
        standbyTime: standbyTime || null,
        priorities: priorities || [],
        additionalRequests: additionalRequests || null
      });
      
      // Pick an available interpreter to associate with the project
      const interpreterResult = await client.query(
        `SELECT id FROM communilab.interpreters ORDER BY created_at DESC LIMIT 1`
      );

      if (interpreterResult.rows.length === 0) {
        throw new Error('No interpreters available to assign to the project');
      }

      const interpreterId = interpreterResult.rows[0].id;

      // First create an interpretation request with the actual columns
      const requestQuery = `
        INSERT INTO communilab.interpretation_requests (
          client_id,
          title,
          description,
          source_language_id,
          target_language_id,
          preferred_start_date,
          preferred_end_date,
          estimated_duration_hours,
          special_requirements,
          urgency_level,
          status
        ) VALUES (
          $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'submitted'
        ) RETURNING id
      `;
      
      const requestResult = await client.query(requestQuery, [
        clientId,
        eventType || '국제 행사',
        projectDescription,
        1,  // Korean as source language
        2,  // English as target language
        eventDate || new Date().toISOString().split('T')[0],
        eventDate || new Date().toISOString().split('T')[0],
        normalizeWorkHours(dailyWorkHours),
        additionalRequests || '',
        1  // 1 = normal urgency level
      ]);
      
      const requestId = requestResult.rows[0].id;
      
      // Now insert the project with the valid request_id
      const projectQuery = `
        INSERT INTO communilab.projects (
          request_id,
          client_id,
          interpreter_id,
          title,
          description,
          status,
          start_datetime,
          end_datetime
        ) VALUES (
          $1, 
          $2, 
          $3,
          $4, 
          $5, 
          'confirmed',
          CURRENT_TIMESTAMP,
          CURRENT_TIMESTAMP + INTERVAL '30 days'
        ) RETURNING *
      `;

      const projectResult = await client.query(projectQuery, [
        requestId,
        clientId,
        interpreterId,
        eventType || '새 프로젝트',
        projectDescription
      ]);

      const project = projectResult.rows[0];

      await client.query('COMMIT');

      res.status(201).json({
        success: true,
        message: '프로젝트가 성공적으로 등록되었습니다.',
        data: {
          id: project.id,
          requestId: project.request_id,
          clientId: project.client_id,
          interpreterId: project.interpreter_id,
          title: project.title,
          description: project.description,
          status: project.status,
          startDatetime: project.start_datetime,
          endDatetime: project.end_datetime,
          createdAt: project.created_at
        }
      });
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  } catch (error) {
    console.error('Project creation error:', error);
    res.status(500).json({
      success: false,
      message: '프로젝트 등록 중 오류가 발생했습니다.',
      error: error.message
    });
  }
});

/**
 * @route   GET /api/projects
 * @desc    Get all projects
 * @access  Public
 */
router.get('/', async (req, res) => {
  try {
    const result = await query(`
      SELECT 
        p.*,
        c.name as client_name
      FROM communilab.projects p
      LEFT JOIN communilab.clients c ON p.client_id = c.id
      ORDER BY p.created_at DESC
      LIMIT 100
    `);

    res.json({
      success: true,
      data: result.rows,
      total: result.rows.length
    });
  } catch (error) {
    console.error('Projects fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch projects'
    });
  }
});

/**
 * @route   GET /api/projects/:id
 * @desc    Get single project by ID
 * @access  Public
 */
router.get('/:id', async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await query(`
      SELECT 
        p.*,
        c.name as client_name
      FROM communilab.projects p
      LEFT JOIN communilab.clients c ON p.client_id = c.id
      WHERE p.id = $1
    `, [id]);

    if (result.rows.length === 0) {
      return res.status(404).json({
        success: false,
        message: 'Project not found'
      });
    }

    res.json({
      success: true,
      data: result.rows[0]
    });
  } catch (error) {
    console.error('Project fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch project'
    });
  }
});

module.exports = router;
