const { Pool } = require('pg');
const fs = require('fs');
const path = require('path');
require('dotenv').config();

const SCHEMA_FILES = [
  '01_database_setup.sql',
  '02_master_tables.sql',
  '03_core_entities.sql',
  '04_business_entities.sql',
  '05_constraints_validation.sql',
  '06_views_procedures.sql',
  '07_projects_schema.sql',
  '08_project_requests_schema.sql'
];

function readSchemaFile(fileName) {
  const schemaDir = path.join(__dirname, '..', '..', '..', 'database', 'schemas');
  const filePath = path.join(schemaDir, fileName);

  if (!fs.existsSync(filePath)) {
    throw new Error(`Schema file not found: ${filePath}`);
  }

  const rawSql = fs.readFileSync(filePath, 'utf-8');

  // 권한 관련 GRANT 구문은 대상 계정이 없으면 실패하므로 제거
  return rawSql
    .split('\n')
    .filter((line) => !line.trim().toUpperCase().startsWith('GRANT '))
    .join('\n');
}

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
  const client = await pool.connect();

  try {
    console.log('⚙️  CommuniLab 스키마 초기화 시작...');
    await client.query('BEGIN');
    await client.query('CREATE SCHEMA IF NOT EXISTS communilab;');
    await client.query('SET search_path TO communilab, public;');

    for (const file of SCHEMA_FILES) {
      const sql = readSchemaFile(file);
      if (!sql.trim()) {
        continue;
      }

      try {
        await client.query(sql);
      } catch (error) {
        // 어떤 파일에서 실패했는지 명확히 하기 위해 재래핑
        throw new Error(`Failed to execute schema file ${file}: ${error.message}`);
      }
    }

    // 마이그레이션 메타데이터 테이블 및 초기 버전 기록
    await client.query(`
      CREATE TABLE IF NOT EXISTS schema_migrations (
        id SERIAL PRIMARY KEY,
        version VARCHAR(20) NOT NULL UNIQUE,
        description TEXT,
        applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        applied_by VARCHAR(100) DEFAULT current_user
      );
    `);

    await client.query(`
      INSERT INTO schema_migrations (version, description)
      VALUES ('001', 'Initial database setup with core tables and constraints')
      ON CONFLICT (version) DO NOTHING;
    `);

    // admin 대시보드에서 사용하는 활동 로그 테이블 (공식 스키마에 없으므로 별도 생성)
    await client.query(`
      CREATE TABLE IF NOT EXISTS activities (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        type VARCHAR(50) NOT NULL
          CHECK (type IN ('new_client', 'project_completed', 'new_request', 'status_change')),
        description TEXT NOT NULL,
        related_id UUID,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
      );
    `);

    await client.query(`
      CREATE INDEX IF NOT EXISTS idx_activities_type ON activities(type);
      CREATE INDEX IF NOT EXISTS idx_activities_timestamp ON activities(timestamp);
    `);

    await client.query('COMMIT');
    console.log('✅ 스키마 초기화 완료');
    return true;
  } catch (error) {
    await client.query('ROLLBACK');
    console.error('❌ 스키마 초기화 실패:', error.message);
    return false;
  } finally {
    client.release();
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
