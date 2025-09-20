# Interpreter Data Load Procedure

## 환경
- Docker 컨테이너: `communilab-backend`
- DB: `communilab` (AWS RDS PostgreSQL)
- CSV 소스: `backend/api/data/interpreters.csv`, `backend/api/data/interpreter_chunks.csv`
- 도구: `docker exec`, 컨테이너 내부 `psql` (`COPY`/SQL), staging 테이블 활용

## 1. 통역사 기본 정보 (`interpreters.csv`)
1. **(선택) BOM 제거**
   ```bash
   python3 - <<'PY'
   from pathlib import Path
   path = Path('backend/api/data/interpreters.csv')
   data = path.read_text(encoding='utf-8-sig')
   path.write_text(data, encoding='utf-8')
   PY
   ```
2. **스테이징 테이블 준비 및 CSV 복사**
   ```bash
   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "CREATE TABLE IF NOT EXISTS communilab.interpreters_staging (talent_id varchar(32), name text, languag varchar(10), school text, average_client_rating numeric, average_comlab_rating numeric, primary_specializations text, has_certificate boolean, has_lecture_exp boolean);"

   docker cp backend/api/data/interpreters.csv communilab-backend:/tmp/interpreters.csv

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "TRUNCATE communilab.interpreters_staging;"

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "\\copy communilab.interpreters_staging FROM '/tmp/interpreters.csv' WITH (FORMAT csv, HEADER true);"
   ```
3. **본 테이블 (`communilab.interpreters`) 로드**
   - 컬럼 보강 및 데이터 초기화
     ```bash
     docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
       -c "ALTER TABLE communilab.interpreters ADD COLUMN IF NOT EXISTS talent_id varchar(32);"

     docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
       -c "TRUNCATE communilab.interpreter_languages, communilab.interpreters RESTART IDENTITY CASCADE;"
     ```
   - 스테이징 → 본 테이블 이동
     ```bash
     docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
       -c "WITH source AS (SELECT * FROM communilab.interpreters_staging WHERE talent_id IS NOT NULL AND talent_id <> ''), inserted AS (INSERT INTO communilab.interpreters (id, talent_id, name, email, education, keywords, overall_rating, status, bio) SELECT gen_random_uuid(), s.talent_id, s.name, lower(s.talent_id) || '@communilab.local', NULLIF(s.school, ''), CASE WHEN s.primary_specializations IS NULL OR s.primary_specializations = '' THEN ARRAY[]::text[] ELSE regexp_split_to_array(s.primary_specializations, '\\s*,\\s*') END, COALESCE((COALESCE(s.average_client_rating,0) + COALESCE(s.average_comlab_rating,0)) / NULLIF((CASE WHEN s.average_client_rating IS NOT NULL THEN 1 ELSE 0 END + CASE WHEN s.average_comlab_rating IS NOT NULL THEN 1 ELSE 0 END),0), 0), 'active', CASE WHEN s.has_certificate IS NOT NULL OR s.has_lecture_exp IS NOT NULL THEN CONCAT('certificate=', COALESCE(s.has_certificate::text,'unknown'), '; lecture=', COALESCE(s.has_lecture_exp::text,'unknown')) ELSE NULL END FROM source s RETURNING id, talent_id) SELECT COUNT(*) FROM inserted;"
     ```
4. **언어 매핑 로드**
   ```bash
   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "INSERT INTO communilab.interpreter_languages (interpreter_id, language_id, proficiency_level, is_native) SELECT i.id, l.id, 5, false FROM communilab.interpreters i JOIN communilab.interpreters_staging s ON s.talent_id = i.talent_id JOIN communilab.languages l ON lower(s.languag) = l.code ON CONFLICT DO NOTHING;"
   ```
5. **`talent_id` 유니크 제약 (중복 방지)**
   ```bash
   docker exec -i communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" <<'SQL'
   DO $$
   BEGIN
       IF NOT EXISTS (
           SELECT 1 FROM pg_constraint WHERE conname = 'interpreters_talent_id_unique'
       ) THEN
           ALTER TABLE communilab.interpreters
           ADD CONSTRAINT interpreters_talent_id_unique UNIQUE (talent_id);
       END IF;
   END;
   $$;
   SQL
   ```

## 2. 통역사 텍스트 청크 (`interpreter_chunks.csv`)
1. **BOM 제거 (필요 시)**
   ```bash
   python3 - <<'PY'
   from pathlib import Path
   path = Path('backend/api/data/interpreter_chunks.csv')
   data = path.read_text(encoding='utf-8-sig')
   path.write_text(data, encoding='utf-8')
   PY
   ```
2. **스테이징 테이블 생성 및 로드**
   ```bash
   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "DROP TABLE IF EXISTS communilab.interpreter_chunks_staging; CREATE TABLE communilab.interpreter_chunks_staging (chunk_id uuid, talent_id varchar(32), source_type text, source_context text, text_chunk text);"

   docker cp backend/api/data/interpreter_chunks.csv communilab-backend:/tmp/interpreter_chunks.csv

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "TRUNCATE communilab.interpreter_chunks_staging;"

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "\\copy communilab.interpreter_chunks_staging FROM '/tmp/interpreter_chunks.csv' WITH (FORMAT csv, HEADER true);"
   ```
3. **본 테이블 생성 및 로드**
   ```bash
   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "CREATE TABLE IF NOT EXISTS communilab.interpreter_chunks (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), interpreter_id uuid NOT NULL REFERENCES communilab.interpreters(id) ON DELETE CASCADE, chunk_index integer NOT NULL, source_type text, source_context text, chunk_text text NOT NULL, created_at timestamp DEFAULT CURRENT_TIMESTAMP, UNIQUE (interpreter_id, chunk_index));"

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "TRUNCATE communilab.interpreter_chunks;"

   docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
     -c "WITH source AS (SELECT s.*, i.id AS interpreter_id, ROW_NUMBER() OVER (PARTITION BY s.talent_id ORDER BY s.chunk_id) AS rn FROM communilab.interpreter_chunks_staging s JOIN communilab.interpreters i ON i.talent_id = s.talent_id) INSERT INTO communilab.interpreter_chunks (id, interpreter_id, chunk_index, source_type, source_context, chunk_text) SELECT gen_random_uuid(), interpreter_id, rn, source_type, source_context, text_chunk FROM source;"
   ```

## 3. 검증 예시
```bash
# 통역사 수 확인
docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
  -c "SELECT COUNT(*) FROM communilab.interpreters;"

# 청크 총 개수 및 통역사별 분포 확인
docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
  -c "SELECT COUNT(*) FROM communilab.interpreter_chunks;"

docker exec communilab-backend psql "postgresql://dbadmin:PostgresAdmin2024!@postgres-main.c6xoc3cbv9lm.us-east-1.rds.amazonaws.com:5432/communilab" \
  -c "SELECT i.talent_id, COUNT(*) FROM communilab.interpreter_chunks c JOIN communilab.interpreters i ON i.id = c.interpreter_id GROUP BY i.talent_id ORDER BY i.talent_id;"
```

## 주의 사항
- `TRUNCATE` 시 연관 테이블(`projects`, `matches`, `project_*`)도 함께 비워지므로 필요한 경우 사전 백업 필수.
- `COPY` 명령은 컨테이너 내부 파일 경로가 필요하므로 `docker cp`로 사전 복사.
- AWS CLI는 사용하지 않았으며, 모든 작업은 Docker 컨테이너 내 `psql` 명령으로 수행.
