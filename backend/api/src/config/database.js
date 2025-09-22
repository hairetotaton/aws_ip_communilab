const { Pool } = require('pg');
require('dotenv').config();

// PostgreSQL 연결 풀 설정
const pool = new Pool({
  host: process.env.DB_HOST,
  port: process.env.DB_PORT,
  database: process.env.DB_NAME,
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  ssl: process.env.DB_SSL === 'true' ? { rejectUnauthorized: false } : false,
  
  // Connection pool settings
  min: parseInt(process.env.DB_POOL_MIN) || 2,
  max: parseInt(process.env.DB_POOL_MAX) || 10,
  idleTimeoutMillis: parseInt(process.env.DB_POOL_IDLE_TIMEOUT) || 30000,
  connectionTimeoutMillis: 5000,
  
  // Query timeout
  query_timeout: 30000,
  statement_timeout: 30000,
});

// 연결 테스트 함수
async function testConnection() {
  try {
    const client = await pool.connect();
    console.log('✅ PostgreSQL 데이터베이스 연결 성공');
    
    // 연결 정보 확인
    const result = await client.query('SELECT version(), current_database(), current_user, now()');
    console.log('📊 데이터베이스 정보:');
    console.log(`   버전: ${result.rows[0].version.split(' ')[0]} ${result.rows[0].version.split(' ')[1]}`);
    console.log(`   데이터베이스: ${result.rows[0].current_database}`);
    console.log(`   사용자: ${result.rows[0].current_user}`);
    console.log(`   시간: ${result.rows[0].now}`);
    
    client.release();
    return true;
  } catch (error) {
    console.error('❌ 데이터베이스 연결 실패:', error.message);
    return false;
  }
}

// 쿼리 실행 헬퍼 함수
async function query(text, params) {
  const start = Date.now();
  try {
    const result = await pool.query(text, params);
    const duration = Date.now() - start;
    console.log(`🔍 쿼리 실행: ${duration}ms`);
    return result;
  } catch (error) {
    console.error('❌ 쿼리 실행 오류:', error.message);
    throw error;
  }
}

// 트랜잭션 헬퍼 함수
async function transaction(callback) {
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    const result = await callback(client);
    await client.query('COMMIT');
    return result;
  } catch (error) {
    await client.query('ROLLBACK');
    throw error;
  } finally {
    client.release();
  }
}

// 스키마 초기화 함수
async function initializeSchema() {
  try {
    // communilab 스키마 생성
    await query(`
      CREATE SCHEMA IF NOT EXISTS communilab;
      SET search_path TO communilab, public;
    `);
    
    // 확장 프로그램 설치
    await query(`
      CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
      CREATE EXTENSION IF NOT EXISTS "pgcrypto";
    `);
    
    // clients 테이블 생성 (단순 버전)
    await query(`
      CREATE TABLE IF NOT EXISTS communilab.clients (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        name VARCHAR(100) NOT NULL,
        email VARCHAR(255) NOT NULL UNIQUE,
        phone VARCHAR(20) NOT NULL,
        company_name VARCHAR(200),
        job_title VARCHAR(100),
        status VARCHAR(20) DEFAULT 'pending' 
          CHECK (status IN ('pending', 'verified', 'active', 'inactive')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);
    
    // projects 테이블 생성
    await query(`
      CREATE TABLE IF NOT EXISTS communilab.projects (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        client_id UUID REFERENCES communilab.clients(id),
        client_name VARCHAR(200) NOT NULL,
        project_name VARCHAR(200) NOT NULL,
        status VARCHAR(20) DEFAULT 'pending' 
          CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled')),
        start_date DATE,
        deadline DATE,
        progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);
    
    // activities 테이블 생성 (for recent activities)
    await query(`
      CREATE TABLE IF NOT EXISTS communilab.activities (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        type VARCHAR(50) NOT NULL 
          CHECK (type IN ('new_client', 'project_completed', 'new_request', 'status_change')),
        description TEXT NOT NULL,
        related_id UUID, -- client_id or project_id
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);
    
    // 인덱스 생성
    await query(`
      CREATE INDEX IF NOT EXISTS idx_clients_email ON communilab.clients(email);
      CREATE INDEX IF NOT EXISTS idx_clients_status ON communilab.clients(status);
      CREATE INDEX IF NOT EXISTS idx_clients_created_at ON communilab.clients(created_at);
      CREATE INDEX IF NOT EXISTS idx_projects_client_id ON communilab.projects(client_id);
      CREATE INDEX IF NOT EXISTS idx_projects_status ON communilab.projects(status);
      CREATE INDEX IF NOT EXISTS idx_projects_created_at ON communilab.projects(created_at);
      CREATE INDEX IF NOT EXISTS idx_activities_type ON communilab.activities(type);
      CREATE INDEX IF NOT EXISTS idx_activities_timestamp ON communilab.activities(timestamp);
    `);
    
    console.log('✅ 스키마 초기화 완료');
    return true;
  } catch (error) {
    console.error('❌ 스키마 초기화 실패:', error.message);
    return false;
  }
}

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('🔄 데이터베이스 연결 종료 중...');
  await pool.end();
  console.log('✅ 데이터베이스 연결 종료 완료');
  process.exit(0);
});

module.exports = {
  pool,
  query,
  transaction,
  testConnection,
  initializeSchema
};