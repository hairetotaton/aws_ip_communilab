-- ==========================================
-- 핵심 엔티티 테이블들
-- ==========================================

SET search_path TO communilab, public;

-- 의뢰인 테이블 (현재 프론트엔드 폼 데이터)
CREATE TABLE clients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 기본 정보 (현재 수집 데이터)
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    
    -- 회사 정보
    company_name VARCHAR(200),
    job_title VARCHAR(100),
    client_code VARCHAR(6) UNIQUE,
    
    -- 추가 정보 (향후 확장)
    preferred_language_id INTEGER REFERENCES languages(id),
    location_id INTEGER REFERENCES locations(id),
    company_size VARCHAR(20), -- startup, sme, enterprise
    industry VARCHAR(100),
    
    -- 시스템 정보
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'active', 'inactive')),
    email_verified_at TIMESTAMP,
    phone_verified_at TIMESTAMP,
    
    -- 메타데이터
    signup_source VARCHAR(50) DEFAULT 'web',
    referral_code VARCHAR(50),
    marketing_consent BOOLEAN DEFAULT false,
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID
);

-- 통역사 테이블
CREATE TABLE interpreters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- 기본 정보
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20),
    date_of_birth DATE,
    gender VARCHAR(10),
    
    -- 학력 및 경력
    education TEXT, -- JSON 형태로 저장 가능
    graduation_year INTEGER,
    experience_years INTEGER,
    career_start_year INTEGER,
    
    -- 전문 정보
    license_number VARCHAR(100),
    license_expiry_date DATE,
    bio TEXT,
    keywords TEXT[], -- PostgreSQL 배열 타입
    
    -- 위치 및 가용성
    location_id INTEGER REFERENCES locations(id),
    is_available BOOLEAN DEFAULT true,
    availability_schedule JSONB, -- 주간 스케줄
    
    -- 평가 정보 (캐시된 값)
    overall_rating DECIMAL(3,2) DEFAULT 0.00,
    total_projects INTEGER DEFAULT 0,
    success_rate DECIMAL(5,2) DEFAULT 0.00,
    
    -- 시스템 정보
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'active', 'inactive', 'suspended')),
    verified_at TIMESTAMP,
    
    -- 감사 필드
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by UUID,
    updated_by UUID
);

-- 통역사-언어 관계 (다대다)
CREATE TABLE interpreter_languages (
    id SERIAL PRIMARY KEY,
    interpreter_id UUID NOT NULL REFERENCES interpreters(id) ON DELETE CASCADE,
    language_id INTEGER NOT NULL REFERENCES languages(id),
    proficiency_level INTEGER NOT NULL CHECK (proficiency_level BETWEEN 1 AND 5),
    is_native BOOLEAN DEFAULT false,
    certification_info TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(interpreter_id, language_id)
);

-- 통역사-전문분야 관계 (다대다)
CREATE TABLE interpreter_specialties (
    id SERIAL PRIMARY KEY,
    interpreter_id UUID NOT NULL REFERENCES interpreters(id) ON DELETE CASCADE,
    specialty_id INTEGER NOT NULL REFERENCES specialties(id),
    experience_years INTEGER DEFAULT 0,
    proficiency_level INTEGER CHECK (proficiency_level BETWEEN 1 AND 5),
    certification_info TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(interpreter_id, specialty_id)
);

-- 인덱스 생성
CREATE INDEX idx_clients_email ON clients(email);
CREATE INDEX idx_clients_status ON clients(status);
CREATE INDEX idx_clients_company ON clients(company_name);
CREATE INDEX idx_clients_created_at ON clients(created_at);

CREATE INDEX idx_interpreters_email ON interpreters(email);
CREATE INDEX idx_interpreters_status ON interpreters(status);
CREATE INDEX idx_interpreters_location ON interpreters(location_id);
CREATE INDEX idx_interpreters_available ON interpreters(is_available);
CREATE INDEX idx_interpreters_rating ON interpreters(overall_rating DESC);

CREATE INDEX idx_interpreter_languages_interpreter ON interpreter_languages(interpreter_id);
CREATE INDEX idx_interpreter_languages_language ON interpreter_languages(language_id);
CREATE INDEX idx_interpreter_specialties_interpreter ON interpreter_specialties(interpreter_id);
CREATE INDEX idx_interpreter_specialties_specialty ON interpreter_specialties(specialty_id);

-- 업데이트 트리거 설정
CREATE TRIGGER update_clients_updated_at BEFORE UPDATE ON clients
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_interpreters_updated_at BEFORE UPDATE ON interpreters
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();