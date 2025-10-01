-- Activity Logs Schema
-- 관리자 대시보드의 활동 기록을 저장합니다.

SET search_path TO communilab, public;

CREATE TABLE IF NOT EXISTS activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type VARCHAR(50) NOT NULL
        CHECK (type IN ('new_client', 'project_completed', 'new_request', 'status_change')),
    description TEXT NOT NULL,
    related_id UUID,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_activities_type ON activities(type);
CREATE INDEX IF NOT EXISTS idx_activities_timestamp ON activities(timestamp);

GRANT SELECT, INSERT, UPDATE, DELETE ON activities TO dbadmin;
