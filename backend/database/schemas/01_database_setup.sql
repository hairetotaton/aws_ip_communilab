-- ==========================================
-- CommuniLab 데이터베이스 초기 설정
-- ==========================================

-- 데이터베이스 생성 (필요시)
-- CREATE DATABASE communilab 
--   WITH OWNER = postgres
--   ENCODING = 'UTF8'
--   LC_COLLATE = 'ko_KR.UTF-8'
--   LC_CTYPE = 'ko_KR.UTF-8'
--   TEMPLATE = template0;

-- 필수 확장 프로그램 설치
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- 텍스트 검색 최적화

-- 스키마 생성
CREATE SCHEMA IF NOT EXISTS communilab;
SET search_path TO communilab, public;

-- 감사 로그용 함수
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 권한 설정
-- GRANT ALL PRIVILEGES ON SCHEMA communilab TO communilab_user;
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA communilab TO communilab_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA communilab TO communilab_user;