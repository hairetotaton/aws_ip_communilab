-- ==========================================
-- CommuniLab 초기 데이터베이스 마이그레이션
-- Migration: 001_initial_setup
-- Created: 2025-08-27
-- ==========================================

\echo 'Starting CommuniLab database migration 001_initial_setup...'

-- 트랜잭션 시작
BEGIN;

-- 1. 기본 설정 및 확장 프로그램
\echo '  → Installing extensions and basic setup...'
\i 01_database_setup.sql

-- 2. 마스터 테이블 생성
\echo '  → Creating master tables...'
\i 02_master_tables.sql

-- 3. 핵심 엔티티 테이블 생성
\echo '  → Creating core entity tables...'
\i 03_core_entities.sql

-- 4. 비즈니스 로직 테이블 생성
\echo '  → Creating business logic tables...'
\i 04_business_entities.sql

-- 5. 제약조건 및 검증 함수
\echo '  → Adding constraints and validation...'
\i 05_constraints_validation.sql

-- 6. 뷰 및 프로시저
\echo '  → Creating views and procedures...'
\i 06_views_procedures.sql

-- 마이그레이션 버전 추적 테이블
CREATE TABLE IF NOT EXISTS schema_migrations (
    id SERIAL PRIMARY KEY,
    version VARCHAR(20) NOT NULL UNIQUE,
    description TEXT,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    applied_by VARCHAR(100) DEFAULT current_user
);

-- 현재 마이그레이션 기록
INSERT INTO schema_migrations (version, description) 
VALUES ('001', 'Initial database setup with core tables and constraints');

-- 트랜잭션 커밋
COMMIT;

\echo 'Migration 001_initial_setup completed successfully!'
\echo ''
\echo 'Next steps:'
\echo '1. Run seed data: psql -d communilab -f seeders/01_master_data.sql'
\echo '2. Run sample data: psql -d communilab -f seeders/02_sample_data.sql'
\echo '3. Verify installation: SELECT * FROM schema_migrations;'