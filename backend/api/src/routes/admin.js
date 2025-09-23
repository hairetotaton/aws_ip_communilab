const express = require('express');
const router = express.Router();
// Use combined auth middleware to support both legacy JWT and Cognito tokens
const { authMiddleware } = require('../middleware/combinedAuth');
const { query } = require('../config/database');

// Apply authentication middleware to all admin routes
router.use(authMiddleware);

/**
 * @route   GET /api/admin/dashboard
 * @desc    Get admin dashboard data
 * @access  Private (Admin only)
 */
router.get('/dashboard', async (req, res) => {
  try {
    // Fetch real statistics from database
    const totalClientsResult = await query('SELECT COUNT(*) FROM communilab.clients');
    const totalClients = parseInt(totalClientsResult.rows[0].count);

    const activeProjectsResult = await query("SELECT COUNT(*) FROM communilab.projects WHERE status = 'in_progress'");
    const activeProjects = parseInt(activeProjectsResult.rows[0].count);

    const completedProjectsResult = await query("SELECT COUNT(*) FROM communilab.projects WHERE status = 'completed'");
    const completedProjects = parseInt(completedProjectsResult.rows[0].count);

    const pendingRequestsResult = await query("SELECT COUNT(*) FROM communilab.project_requests WHERE status = 'pending'");
    const pendingRequests = parseInt(pendingRequestsResult.rows[0].count);

    // Fetch recent activities
    const activitiesResult = await query(`
      SELECT id, type, description, timestamp 
      FROM communilab.activities 
      ORDER BY timestamp DESC 
      LIMIT 5
    `);

    // If no activities exist, create some sample ones based on recent clients
    let recentActivities = activitiesResult.rows;
    if (recentActivities.length === 0) {
      const recentClientsResult = await query(`
        SELECT name, created_at 
        FROM communilab.clients 
        ORDER BY created_at DESC 
        LIMIT 3
      `);
      
      recentActivities = recentClientsResult.rows.map((client, index) => ({
        id: index + 1,
        type: 'new_client',
        description: `New client registered: ${client.name}`,
        timestamp: client.created_at
      }));
    }

    const dashboardData = {
      statistics: {
        totalClients,
        activeProjects,
        completedProjects,
        pendingRequests
      },
      recentActivities,
      systemHealth: {
        status: 'operational',
        uptime: process.uptime(),
        timestamp: new Date().toISOString()
      }
    };

    res.json({
      success: true,
      data: dashboardData,
      user: req.user
    });
  } catch (error) {
    console.error('Dashboard error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch dashboard data'
    });
  }
});

/**
 * @route   GET /api/admin/project-requests
 * @desc    Get project request submissions
 * @access  Private (Admin only)
 */
router.get('/project-requests', async (req, res) => {
  try {
    const result = await query(`
      SELECT 
        id,
        client_id,
        client_name,
        client_email,
        company_name,
        event_type,
        event_name,
        event_date,
        required_people,
        standby_time,
        additional_requests,
        experience_level,
        daily_work_hours,
        status,
        created_at,
        interpretation_types,
        languages,
        industries,
        priorities
      FROM communilab.project_request_details
      ORDER BY created_at DESC
      LIMIT 100
    `);

    const toArray = (value) => {
      if (!value) return [];
      if (Array.isArray(value)) return value;
      if (typeof value === 'string') {
        try {
          return JSON.parse(value);
        } catch (error) {
          console.error('Failed to parse JSON array field:', error.message);
        }
      }
      return value;
    };

    const requests = result.rows.map((row) => ({
      id: row.id,
      clientId: row.client_id,
      clientName: row.client_name,
      clientEmail: row.client_email,
      companyName: row.company_name,
      eventType: row.event_type,
      eventName: row.event_name,
      eventDate: row.event_date,
      requiredPeople: row.required_people,
      standbyTime: row.standby_time,
      additionalRequests: row.additional_requests,
      experienceLevel: row.experience_level,
      dailyWorkHours: row.daily_work_hours,
      status: row.status,
      createdAt: row.created_at,
      interpretationTypes: toArray(row.interpretation_types),
      languages: toArray(row.languages),
      industries: toArray(row.industries),
      priorities: toArray(row.priorities)
    }));

    res.json({
      success: true,
      data: requests,
      total: requests.length
    });
  } catch (error) {
    console.error('Project requests fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch project requests'
    });
  }
});

/**
 * @route   GET /api/admin/clients
 * @desc    Get all clients with details
 * @access  Private (Admin only)
 */
router.get('/clients', async (req, res) => {
  try {
    // Fetch real clients from database
    const clientsResult = await query(`
      SELECT 
        id,
        name,
        phone,
        email,
        company_name,
        job_title,
        client_code,
        status,
        created_at,
        updated_at
      FROM communilab.clients
      ORDER BY created_at DESC
      LIMIT 100
    `);

    const clients = clientsResult.rows.map(client => ({
      id: client.id,
      name: client.name,
      phone: client.phone,
      email: client.email,
      companyName: client.company_name,
      jobTitle: client.job_title,
      clientCode: client.client_code,
      status: client.status || 'pending',
      registeredAt: client.created_at,
      updatedAt: client.updated_at
    }));

    res.json({
      success: true,
      data: clients,
      total: clients.length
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
 * @route   PATCH /api/admin/clients/:id/code
 * @desc    Update a client's code
 * @access  Private (Admin only)
 */
router.patch('/clients/:id/code', async (req, res) => {
  const { id } = req.params;
  const { clientCode } = req.body;

  // Server-side validation
  if (!clientCode || !/^[A-Z]{2,6}$/.test(clientCode)) {
    return res.status(400).json({
      success: false,
      message: '고객사 코드는 2~6자의 영어 대문자만 사용할 수 있습니다.'
    });
  }

  try {
    const result = await query(
      'UPDATE communilab.clients SET client_code = $1, updated_at = CURRENT_TIMESTAMP WHERE id = $2 RETURNING id, client_code, updated_at',
      [clientCode, id]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ success: false, message: '해당 ID의 의뢰인을 찾을 수 없습니다.' });
    }

    res.json({
      success: true,
      message: '고객사 코드가 성공적으로 업데이트되었습니다.',
      data: {
        clientId: result.rows[0].id,
        clientCode: result.rows[0].client_code,
        updatedAt: result.rows[0].updated_at
      }
    });
  } catch (error) {
    console.error('Client code update error:', error);

    // Handle unique constraint violation (PostgreSQL error code 23505)
    if (error.code === '23505') {
      return res.status(409).json({
        success: false,
        message: '이미 사용 중인 고객사 코드입니다. 다른 코드를 입력해주세요.'
      });
    }

    res.status(500).json({
      success: false,
      message: '서버 오류로 인해 고객사 코드를 업데이트하지 못했습니다.'
    });
  }
});

/**
 * @route   GET /api/admin/users
 * @desc    Get all users
 * @access  Private (Admin only)
 */
router.get('/users', async (req, res) => {
  try {
    // Mock data for now
    const users = [
      {
        id: 1,
        username: 'admin',
        email: 'admin@communilab.com',
        role: 'admin',
        createdAt: '2024-01-01T00:00:00Z',
        lastLogin: new Date().toISOString()
      }
    ];

    res.json({
      success: true,
      data: users,
      total: users.length
    });
  } catch (error) {
    console.error('Users fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch users'
    });
  }
});

/**
 * @route   GET /api/admin/projects
 * @desc    Get all projects
 * @access  Private (Admin only)
 */
router.get('/projects', async (req, res) => {
  try {
    // Fetch real projects from database
    const projectsResult = await query(`
      SELECT 
        p.id,
        c.name as client_name,
        p.title as project_name,
        p.status,
        p.start_datetime::date as start_date,
        p.end_datetime::date as deadline,
        CASE 
          WHEN p.status = 'completed' THEN 100
          WHEN p.status = 'in_progress' THEN 
            CASE 
              WHEN p.start_datetime IS NOT NULL AND p.end_datetime IS NOT NULL THEN
                LEAST(100, GREATEST(0, 
                  ROUND(
                    (EXTRACT(EPOCH FROM (NOW() - p.start_datetime)) / 
                     EXTRACT(EPOCH FROM (p.end_datetime - p.start_datetime))) * 100
                  )::INTEGER
                ))
              ELSE 0
            END
          ELSE 0
        END as progress
      FROM communilab.projects p
      LEFT JOIN communilab.clients c ON p.client_id = c.id
      ORDER BY p.created_at DESC
      LIMIT 50
    `);

    const projects = projectsResult.rows.map(project => ({
      id: project.id,
      clientName: project.client_name || 'Unknown Client',
      projectName: project.project_name || 'Untitled Project',
      status: project.status || 'pending', 
      startDate: project.start_date,
      deadline: project.deadline,
      progress: project.progress || 0
    }));

    res.json({
      success: true,
      data: projects,
      total: projects.length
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
 * @route   GET /api/admin/settings
 * @desc    Get admin settings
 * @access  Private (Admin only)
 */
router.get('/settings', async (req, res) => {
  try {
    const settings = {
      general: {
        siteName: 'CommuniLab Admin',
        timezone: 'Asia/Seoul',
        language: 'ko-KR'
      },
      security: {
        passwordMinLength: 8,
        sessionTimeout: 3600,
        twoFactorEnabled: false
      },
      notifications: {
        emailEnabled: true,
        smsEnabled: false,
        pushEnabled: false
      }
    };

    res.json({
      success: true,
      data: settings
    });
  } catch (error) {
    console.error('Settings fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to fetch settings'
    });
  }
});

/**
 * @route   PUT /api/admin/settings
 * @desc    Update admin settings
 * @access  Private (Admin only)
 */
router.put('/settings', async (req, res) => {
  try {
    const { settings } = req.body;

    // In a real application, this would update settings in database
    console.log('Updating settings:', settings);

    res.json({
      success: true,
      message: 'Settings updated successfully',
      data: settings
    });
  } catch (error) {
    console.error('Settings update error:', error);
    res.status(500).json({
      success: false,
      message: 'Failed to update settings'
    });
  }
});

module.exports = router;
