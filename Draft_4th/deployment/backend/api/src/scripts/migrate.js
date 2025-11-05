#!/usr/bin/env node

/**
 * 테스트 및 로컬 개발 환경에서 PostgreSQL 스키마를 초기화하기 위한 스크립트입니다.
 * `initializeSchema`는 기존 데이터베이스 연결 설정을 재사용하며,
 * docker-compose.test.yml에서 이 스크립트를 호출하여 매 실행 시 깨끗한 상태를 보장합니다.
 */

const { initializeSchema, pool } = require('../config/database');

async function migrate() {
  const targetEnv = process.env.NODE_ENV || 'development';
  console.log(`[db:migrate] starting schema initialization (NODE_ENV=${targetEnv})`);

  if (process.env.SKIP_DB_MIGRATE === 'true') {
    console.log('[db:migrate] SKIP_DB_MIGRATE=true detected. Skipping schema initialization to protect shared databases.');
    await pool.end();
    return;
  }

  const success = await initializeSchema();

  if (!success) {
    console.error('[db:migrate] schema initialization failed');
    process.exitCode = 1;
  } else {
    console.log('[db:migrate] schema initialization finished successfully');
  }

  await pool.end();
}

migrate().catch((error) => {
  console.error('[db:migrate] unexpected error', error);
  process.exit(1);
});
