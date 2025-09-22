const express = require('express');
const router = express.Router();
const { query } = require('../config/database');
const { sendNewClientNotification } = require('../services/notificationService');
const { authMiddleware } = require('../middleware/combinedAuth');

// NOTE: POST /api/clients is PUBLIC for client registration
// GET endpoints are PROTECTED for admin access only

/**
 * @route   POST /api/clients
 * @desc    Register a new client (PUBLIC - for signup form)
 * @access  Public
 */
router.post('/', async (req, res) => {
  try {
    const { name, email, phone, companyName, jobTitle } = req.body;

    // Validate required fields
    if (!name || !email || !phone) {
      return res.status(400).json({
        success: false,
        message: '필수 항목을 모두 입력해주세요.'
      });
    }

    // Mock data response when database is not available
    try {
      // Insert client into database
      const insertQuery = `
        INSERT INTO communilab.clients (
          name, email, phone, company_name, job_title, status, created_at, updated_at
        ) VALUES (
          $1, $2, $3, $4, $5, 'pending', NOW(), NOW()
        ) RETURNING *
      `;

      const result = await query(insertQuery, [
        name, email, phone, companyName || null, jobTitle || null
      ]);

      const client = result.rows[0];

      sendNewClientNotification({
        id: client.id,
        name: client.name,
        email: client.email,
        phone: client.phone,
        companyName: client.company_name,
        jobTitle: client.job_title,
        status: client.status,
        createdAt: client.created_at
      }).catch((notifyError) => {
        console.error('새 의뢰인 알림 전송 실패:', notifyError.message);
      });

      res.status(201).json({
        success: true,
        message: '의뢰인 정보가 성공적으로 등록되었습니다.',
        data: {
          id: client.id,
          name: client.name,
          email: client.email,
          phone: client.phone,
          companyName: client.company_name,
          jobTitle: client.job_title,
          status: client.status,
          createdAt: client.created_at
        }
      });
    } catch (dbError) {
      console.error('❌ 의뢰인 등록 실패:', dbError);

      if (dbError.code === '23505') {
        return res.status(409).json({
          success: false,
          message: '이미 등록된 이메일입니다. 다른 이메일을 사용하거나 관리자에게 문의해 주세요.'
        });
      }

      if (['ECONNREFUSED', 'ENOTFOUND'].includes(dbError.code) ||
          dbError.message?.includes('getaddrinfo') ||
          dbError.message?.includes('ECONNREFUSED')) {
        return res.status(503).json({
          success: false,
          message: '데이터베이스와 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.'
        });
      }

      res.status(500).json({
        success: false,
        message: '등록 중 오류가 발생했습니다.',
        error: process.env.NODE_ENV === 'development' ? dbError.message : undefined
      });
    }
  } catch (error) {
    console.error('Client registration error:', error);
    res.status(500).json({
      success: false,
      message: '등록 중 오류가 발생했습니다.',
      error: error.message
    });
  }
});

/**
 * @route   GET /api/clients
 * @desc    Get all clients
 * @access  Protected - Requires authentication
 */
router.get('/', authMiddleware, async (req, res) => {
  try {
    const result = await query(`
      SELECT * FROM communilab.clients 
      ORDER BY created_at DESC 
      LIMIT 100
    `);

    res.json({
      success: true,
      data: result.rows,
      total: result.rows.length
    });
  } catch (error) {
    console.error('Clients fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch clients'
    });
  }
});

/**
 * @route   GET /api/clients/:id
 * @desc    Get single client by ID
 * @access  Protected - Requires authentication
 */
router.get('/:id', authMiddleware, async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await query(
      'SELECT * FROM communilab.clients WHERE id = $1',
      [id]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({
        success: false,
        message: 'Client not found'
      });
    }

    res.json({
      success: true,
      data: result.rows[0]
    });
  } catch (error) {
    console.error('Client fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch client'
    });
  }
});

module.exports = router;
