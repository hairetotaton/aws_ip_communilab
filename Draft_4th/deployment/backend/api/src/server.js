const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const morgan = require('morgan');
const compression = require('compression');
const rateLimit = require('express-rate-limit');
require('dotenv').config({ path: require('path').join(__dirname, '..', '.env') });

// 데이터베이스 연결
const { testConnection, initializeSchema } = require('./config/database');

// 라우터 import
const authRoutes = require('./routes/auth');
const cognitoAuthRoutes = require('./routes/cognitoAuth'); // AWS Cognito 인증
const adminRoutes = require('./routes/admin');
const clientRoutes = require('./routes/clients');
const projectsRoutes = require('./routes/projects');
const recommendationRoutes = require('./routes/recommendations');
const projectRequestsRoutes = require('./routes/project-requests');
// const setupRoutes = require('./routes/setup');

const app = express();
const PORT = process.env.PORT || 8080;

// Rate Limiting
const limiter = rateLimit({
  windowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS) || 15 * 60 * 1000, // 15분
  max: parseInt(process.env.RATE_LIMIT_MAX_REQUESTS) || 100, // 요청 제한
  message: {
    error: 'Too many requests from this IP, please try again later.'
  }
});

// 미들웨어 설정
app.use(helmet()); // 보안 헤더
app.use(compression()); // 응답 압축
app.use(morgan('combined')); // 로깅
app.use(limiter); // Rate limiting

// CORS 설정 - Cloud9 환경 지원 추가
const allowedOrigins = process.env.ALLOWED_ORIGINS ? 
  process.env.ALLOWED_ORIGINS.split(',') : 
  ['http://localhost:3000', 'http://localhost:5173'];

// CORS origin 검증 함수 - Cloud9 VFS URL 패턴 포함
const corsOptions = {
  origin: (origin, callback) => {
    // 요청 origin이 없는 경우 (같은 origin 또는 Postman 등)
    if (!origin) return callback(null, true);
    
    // 허용된 origin 목록에 있는 경우
    if (allowedOrigins.includes(origin)) {
      return callback(null, true);
    }
    
    // Cloud9 VFS URL 패턴 검사
    if (origin.includes('.vfs.cloud9.') && origin.includes('.amazonaws.com')) {
      return callback(null, true);
    }
    
    // localhost 개발 환경
    if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
      return callback(null, true);
    }
    
    // 그 외의 경우 거부
    callback(new Error('Not allowed by CORS'));
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization'],
  exposedHeaders: ['Authorization']
};

app.use(cors(corsOptions));

// Body parsing
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

// 정적 파일 제공 (관리자 페이지)
app.use(express.static('public'));

// Health check 엔드포인트
app.get('/health', async (req, res) => {
  try {
    // Quick database connectivity check
    const { pool } = require('./config/database');
    const dbStart = Date.now();
    const dbResult = await pool.query('SELECT current_database(), current_user, now()');
    const dbResponseTime = Date.now() - dbStart;
    
    res.json({ 
      status: 'OK', 
      message: 'CommuniLab API Server is running',
      timestamp: new Date().toISOString(),
      uptime: process.uptime(),
      database: {
        status: 'connected',
        responseTime: dbResponseTime,
        name: dbResult.rows[0].current_database,
        user: dbResult.rows[0].current_user,
        serverTime: dbResult.rows[0].now
      }
    });
  } catch (error) {
    res.status(503).json({ 
      status: 'DEGRADED', 
      message: 'CommuniLab API Server is running but database is unavailable',
      timestamp: new Date().toISOString(),
      uptime: process.uptime(),
      database: {
        status: 'disconnected',
        error: error.message
      }
    });
  }
});

// API 라우트 설정
app.use('/api/auth', authRoutes); // 기존 인증 (하드코딩)
app.use('/api/cognito', cognitoAuthRoutes); // AWS Cognito 인증
app.use('/api/admin', adminRoutes);
app.use('/api/clients', clientRoutes);
app.use('/api/project-requests', projectRequestsRoutes);
app.use('/api/projects', projectsRoutes);
app.use('/api/recommendations', recommendationRoutes);
// app.use('/api/setup', setupRoutes);

// React SPA 라우팅 핸들러 - API가 아닌 모든 요청에 대해 index.html 서비스
app.get('*', (req, res) => {
  // API 경로는 404 에러 반환
  if (req.path.startsWith('/api/')) {
    return res.status(404).json({ 
      error: 'API route not found',
      path: req.originalUrl,
      timestamp: new Date().toISOString()
    });
  }
  
  // 기타 모든 경로는 React 앱 서비스 (client-side routing)
  res.sendFile(require('path').join(__dirname, '..', 'public', 'index.html'));
});

// 전역 에러 핸들러
app.use((err, req, res, next) => {
  console.error('🚨 서버 오류:', err.stack);
  
  // 개발 환경에서만 상세 에러 정보 노출
  const isDevelopment = process.env.NODE_ENV === 'development';
  
  res.status(err.status || 500).json({ 
    error: err.message || 'Internal Server Error',
    ...(isDevelopment && { stack: err.stack }),
    timestamp: new Date().toISOString()
  });
});

// 서버 시작 함수
async function startServer() {
  try {
    console.log('🚀 CommuniLab API 서버 시작 중...');
    
    // 데이터베이스 연결 테스트 (실패해도 서버는 시작)
    console.log('⚠️  개발 모드: 데이터베이스 연결 없이 서버 시작');
    const dbConnected = await testConnection().catch(() => false);
    if (dbConnected) {
      console.log('✅ 데이터베이스 연결 성공');
      // 스키마 초기화
      await initializeSchema();
    } else {
      console.log('⚠️  데이터베이스 연결 실패 - Mock 모드로 실행');
    }
    
    // 서버 시작
    app.listen(PORT, () => {
      console.log('✅ 서버 시작 완료!');
      console.log(`📍 서버 주소: http://localhost:${PORT}`);
      console.log(`📍 Health Check: http://localhost:${PORT}/health`);
      console.log(`📍 API 엔드포인트: http://localhost:${PORT}/api/clients`);
      console.log(`🌍 환경: ${process.env.NODE_ENV || 'development'}`);
      console.log(`🔒 CORS 허용 도메인: ${allowedOrigins.join(', ')}`);
    });
    
  } catch (error) {
    console.error('❌ 서버 시작 실패:', error.message);
    process.exit(1);
  }
}

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('🔄 서버 종료 시그널 받음 (SIGTERM)');
  process.exit(0);
});

process.on('SIGINT', () => {
  console.log('🔄 서버 종료 시그널 받음 (SIGINT)');
  process.exit(0);
});

// 처리되지 않은 에러 핸들링
process.on('unhandledRejection', (reason, promise) => {
  console.error('🚨 Unhandled Rejection at:', promise, 'reason:', reason);
});

process.on('uncaughtException', (error) => {
  console.error('🚨 Uncaught Exception:', error);
  process.exit(1);
});

// 서버 시작
startServer();

module.exports = app;
