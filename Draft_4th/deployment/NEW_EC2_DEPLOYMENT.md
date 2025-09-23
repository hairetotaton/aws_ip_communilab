# AWS CommuniLab 신규 EC2 배포 가이드

새 EC2 인스턴스에 CommuniLab 서비스를 재배포할 때 필요한 환경 설정, 데이터베이스 마이그레이션, 애플리케이션 실행 절차를 정리했습니다.

## 1. 사전 준비
- Docker, Docker Compose, Git이 설치된 Amazon Linux 2 또는 Ubuntu EC2 인스턴스
- RDS(PostgreSQL) 자격 증명 및 호스트 정보
- AWS Cognito User Pool과 App Client 정보
- (선택) AWS SES 발신 이메일 계정

## 2. 저장소와 디렉터리 구조
- 저장소를 `/home/ec2-user/environment/AWS_IP_Communilab` 아래에 클론합니다.
- 배포 작업은 `Draft_4th/deployment` 디렉터리에서 수행합니다.
- 데이터베이스 스키마 파일은 `backend/database/schemas`, 마이그레이션 스크립트는 `backend/database/migrations`에 위치합니다.

## 3. 환경 변수 및 비밀 값 교체
- `deployment/docker-compose.yml`의 환경 변수 항목을 대상 환경 값으로 변경합니다.
  - `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSL`
  - `ALLOWED_ORIGINS`, `JWT_SECRET`, 경고 이메일 주소
  - Cognito 관련 값: `COGNITO_USER_POOL_ID`, `COGNITO_CLIENT_ID`, `AWS_REGION`
- `init-db` 서비스의 `POSTGRES_URL`도 동일한 DB 접속 정보로 수정합니다.
- `backend/api/.env`도 동일한 값으로 맞춰 둡니다 (운영에서는 Secrets Manager/SSM 사용 권장).
- `frontend/client-portal/.env`, `.env.production`의 `VITE_API_URL`, `VITE_COGNITO_*` 값도 새 도메인/풀 정보로 변경하고 `docker-compose.yml`의 `build.args`와 일치시킵니다.

## 4. 네트워킹 및 인프라 체크리스트
- 신규 EC2 보안 그룹에서 8080(프런트), 3001(백엔드 API), 필요 시 9000(Portainer) 포트를 허용합니다.
- EC2 보안 그룹이 RDS(PostgreSQL 5432)에 접근 가능한지 확인합니다.
- 외부에 노출할 경우 ALB 또는 Nginx 리버스 프록시, HTTPS 인증서를 구성하고 도메인을 `ALLOWED_ORIGINS`와 프런트 `.env`에 반영합니다.

## 5. 데이터베이스 마이그레이션
`Draft_4th/deployment/docker-compose.yml`에는 `init-db` 서비스가 포함되어 `docker compose up` 시 자동으로 `migrations/001_initial_setup.sql`을 실행합니다. 스크립트는 `\ir ../schemas/*.sql`을 통해 01~08 스키마 전체를 반영하며, `ON CONFLICT`로 안전하게 재실행됩니다. 수동으로 실행하고 싶다면 아래 명령을 참고하세요.

```bash
cd /home/ec2-user/environment/AWS_IP_Communilab/Draft_4th/deployment/backend/database
psql "host=<RDS_HOST> port=5432 dbname=<DB_NAME> user=<DB_USER> password=<DB_PASSWORD> sslmode=require" \
  -f migrations/001_initial_setup.sql
```

- 필요 시 결과 확인:
  - `psql "..." -c "\dt communilab.project_requests"`
  - `psql "..." -c "SELECT version, applied_at FROM communilab.schema_migrations ORDER BY applied_at DESC;"`

## 6. 컨테이너 빌드 및 실행
1. `Draft_4th/deployment`에서 `docker compose pull`(필요 시) 실행
2. `docker compose up -d --build`
   - `init-db` → `backend` → `frontend` 순으로 기동하며, 각각 이전 단계가 완료되어야 다음 서비스가 실행됩니다.
3. 정상 동작 확인
   - 프런트: `https://<도메인>/health`
   - 백엔드: `https://<도메인>/api/health`
4. 로그 확인: `docker compose logs -f backend frontend`

## 7. 배포 후 점검 항목
- Cognito 로그인/토큰 발급 흐름 테스트
- DB 연결 및 프로젝트 요청 생성 API 호출 확인 (`/api/project-requests`)
- 관리자 대시보드·프런트엔드 UI에서 프로젝트/요청 데이터가 정상 표시되는지 검증
- 모니터링(Portainer 등) 필요 시 `docker compose --profile monitoring up -d`

## 8. 문제 해결 팁
- `project_requests` 관련 오류가 발생하면 `001_initial_setup.sql`을 재실행해 07/08 스키마가 적용됐는지 확인합니다.
- DB 연결 오류 시 RDS 보안 그룹, 비밀번호, `DB_SSL` 설정을 재확인합니다.
- 프런트에서 API CORS 이슈가 있으면 `ALLOWED_ORIGINS`와 프런트 `.env`의 URL을 재검토합니다.
