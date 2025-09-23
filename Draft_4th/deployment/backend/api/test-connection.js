const { Pool } = require('pg');
require('dotenv').config();

console.log('🔗 PostgreSQL 연결 테스트 시작...');
console.log(`호스트: ${process.env.DB_HOST}`);
console.log(`포트: ${process.env.DB_PORT}`);
console.log(`데이터베이스: ${process.env.DB_NAME}`);
console.log(`사용자: ${process.env.DB_USER}`);

const pool = new Pool({
  host: process.env.DB_HOST,
  port: process.env.DB_PORT,
  database: 'postgres', // 기본 postgres 데이터베이스에 먼저 연결
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  ssl: { rejectUnauthorized: false },
  connectionTimeoutMillis: 10000,
  query_timeout: 10000,
  statement_timeout: 10000,
});

async function testConnection() {
  let client;
  try {
    console.log('📡 연결 시도 중...');
    client = await pool.connect();
    console.log('✅ PostgreSQL 연결 성공!');
    
    // 버전 확인
    const versionResult = await client.query('SELECT version()');
    console.log('📋 PostgreSQL 버전:', versionResult.rows[0].version);
    
    // 현재 데이터베이스 목록 확인
    const dbResult = await client.query(`
      SELECT datname FROM pg_database 
      WHERE datistemplate = false 
      ORDER BY datname
    `);
    console.log('📊 기존 데이터베이스 목록:');
    dbResult.rows.forEach(row => {
      console.log(`  - ${row.datname}`);
    });
    
    // communilab 데이터베이스 존재 확인
    const communilabExists = dbResult.rows.some(row => row.datname === 'communilab');
    
    if (!communilabExists) {
      console.log('🏗️ communilab 데이터베이스 생성 중...');
      await client.query('CREATE DATABASE communilab');
      console.log('✅ communilab 데이터베이스 생성 완료!');
    } else {
      console.log('✅ communilab 데이터베이스가 이미 존재합니다.');
    }
    
    client.release();
    
    // communilab 데이터베이스에 연결하여 테이블 확인
    const communilabPool = new Pool({
      host: process.env.DB_HOST,
      port: process.env.DB_PORT,
      database: 'communilab',
      user: process.env.DB_USER,
      password: process.env.DB_PASSWORD,
      ssl: { rejectUnauthorized: false }
    });
    
    const communilabClient = await communilabPool.connect();
    console.log('📋 communilab 데이터베이스에 연결됨');
    
    // 스키마 생성
    await communilabClient.query('CREATE SCHEMA IF NOT EXISTS communilab');
    await communilabClient.query('SET search_path TO communilab, public');
    
    // UUID 확장 설치
    await communilabClient.query('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"');
    
    // clients 테이블 생성
    await communilabClient.query(`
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
      )
    `);
    
    console.log('✅ clients 테이블 생성 완료!');
    
    communilabClient.release();
    await communilabPool.end();
    
    console.log('🎉 모든 설정이 완료되었습니다!');
    
  } catch (error) {
    console.error('❌ 연결 실패:', error.message);
    console.error('상세 오류:', error.code, error.detail);
  } finally {
    if (client) client.release();
    await pool.end();
  }
}

testConnection();