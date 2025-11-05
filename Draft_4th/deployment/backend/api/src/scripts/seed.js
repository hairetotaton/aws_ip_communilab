#!/usr/bin/env node

/**
 * CommuniLab 테스트/개발 환경용 시드 데이터를 주입합니다.
 */

const { seedSampleData } = require('./seed-sample-data');
const { pool } = require('../config/database');

async function seed() {
  const targetEnv = process.env.NODE_ENV || 'development';
  console.log(`[db:seed] inserting seed data (NODE_ENV=${targetEnv})`);

  try {
    await seedSampleData();
    console.log('[db:seed] completed successfully');
  } catch (error) {
    console.error('[db:seed] failed to seed database', error);
    process.exitCode = 1;
  } finally {
    await pool.end();
  }
}

seed().catch((error) => {
  console.error('[db:seed] unexpected error', error);
  process.exit(1);
});
