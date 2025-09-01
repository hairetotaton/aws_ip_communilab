# CommuniLab AI 전문가 추천 시스템 - 시스템 아키텍처 문서

## 📋 목차
1. [시스템 파일 트리 구조](#시스템-파일-트리-구조)
2. [시스템 플로우 다이어그램](#시스템-플로우-다이어그램)
3. [아키텍처 컴포넌트 상세](#아키텍처-컴포넌트-상세)
4. [데이터 플로우](#데이터-플로우)
5. [배포 아키텍처](#배포-아키텍처)

---

## 🗂️ 시스템 파일 트리 구조

### 전체 프로젝트 구조
```
communilab-ai-recommendation-system/
├── 📁 frontend/                           # Next.js 프론트엔드 애플리케이션
│   ├── 📁 app/                           # Next.js 13+ App Router
│   │   ├── 📁 (auth)/                    # 인증 관련 라우트 그룹
│   │   │   ├── login/
│   │   │   │   └── page.tsx
│   │   │   └── register/
│   │   │       └── page.tsx
│   │   ├── 📁 dashboard/                 # 메인 대시보드
│   │   │   ├── page.tsx
│   │   │   └── layout.tsx
│   │   ├── 📁 experts/                   # 전문가 관리
│   │   │   ├── page.tsx                  # 전문가 목록
│   │   │   ├── [id]/
│   │   │   │   ├── page.tsx              # 전문가 상세
│   │   │   │   └── edit/
│   │   │   │       └── page.tsx          # 전문가 정보 수정
│   │   │   └── create/
│   │   │       └── page.tsx              # 새 전문가 등록
│   │   ├── 📁 projects/                  # 프로젝트 관리
│   │   │   ├── page.tsx                  # 프로젝트 목록
│   │   │   ├── [id]/
│   │   │   │   ├── page.tsx              # 프로젝트 상세
│   │   │   │   ├── requirements/
│   │   │   │   │   └── page.tsx          # 요구사항 설정
│   │   │   │   └── recommendations/
│   │   │   │       └── page.tsx          # 추천 결과
│   │   │   └── create/
│   │   │       └── page.tsx              # 새 프로젝트 생성
│   │   ├── 📁 recommendations/           # 추천 관련
│   │   │   ├── [runId]/
│   │   │   │   ├── page.tsx              # 추천 결과 보기
│   │   │   │   └── compare/
│   │   │   │       └── page.tsx          # 전문가 비교
│   │   │   └── history/
│   │   │       └── page.tsx              # 추천 히스토리
│   │   ├── 📁 reports/                   # 보고서
│   │   │   ├── page.tsx                  # 보고서 목록
│   │   │   └── [id]/
│   │   │       └── page.tsx              # 보고서 상세
│   │   ├── 📁 admin/                     # 관리자 패널
│   │   │   ├── page.tsx                  # 관리자 대시보드
│   │   │   ├── users/
│   │   │   │   └── page.tsx              # 사용자 관리
│   │   │   ├── system/
│   │   │   │   └── page.tsx              # 시스템 설정
│   │   │   └── analytics/
│   │   │       └── page.tsx              # 분석 및 통계
│   │   ├── layout.tsx                    # 전체 레이아웃
│   │   └── page.tsx                      # 홈페이지
│   │
│   ├── 📁 components/                    # 재사용 컴포넌트
│   │   ├── 📁 ui/                        # shadcn/ui 컴포넌트
│   │   │   ├── button.tsx
│   │   │   ├── input.tsx
│   │   │   ├── card.tsx
│   │   │   ├── dialog.tsx
│   │   │   └── chart.tsx
│   │   ├── 📁 forms/                     # 폼 컴포넌트
│   │   │   ├── ExpertForm.tsx
│   │   │   ├── ProjectForm.tsx
│   │   │   ├── RequirementsForm.tsx
│   │   │   └── VerificationForm.tsx
│   │   ├── 📁 charts/                    # 차트 컴포넌트
│   │   │   ├── RadarChart.tsx
│   │   │   ├── SkillHeatmap.tsx
│   │   │   └── ScoreBreakdown.tsx
│   │   ├── 📁 expert/                    # 전문가 관련 컴포넌트
│   │   │   ├── ExpertCard.tsx
│   │   │   ├── ExpertProfile.tsx
│   │   │   ├── SkillTags.tsx
│   │   │   └── VerificationBadge.tsx
│   │   ├── 📁 recommendation/            # 추천 관련 컴포넌트
│   │   │   ├── RecommendationCard.tsx
│   │   │   ├── ComparisonMatrix.tsx
│   │   │   ├── ScoreExplanation.tsx
│   │   │   └── FilterPanel.tsx
│   │   ├── 📁 layout/                    # 레이아웃 컴포넌트
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   ├── Navigation.tsx
│   │   │   └── Footer.tsx
│   │   └── 📁 common/                    # 공통 컴포넌트
│   │       ├── Loading.tsx
│   │       ├── ErrorBoundary.tsx
│   │       ├── SearchBar.tsx
│   │       └── Pagination.tsx
│   │
│   ├── 📁 lib/                           # 유틸리티 및 설정
│   │   ├── 📁 api/                       # API 클라이언트
│   │   │   ├── client.ts                 # Axios 설정
│   │   │   ├── auth.ts                   # 인증 API
│   │   │   ├── experts.ts                # 전문가 API
│   │   │   ├── projects.ts               # 프로젝트 API
│   │   │   ├── recommendations.ts        # 추천 API
│   │   │   └── reports.ts                # 보고서 API
│   │   ├── 📁 stores/                    # Zustand 상태 관리
│   │   │   ├── authStore.ts
│   │   │   ├── expertStore.ts
│   │   │   ├── projectStore.ts
│   │   │   └── uiStore.ts
│   │   ├── 📁 hooks/                     # 커스텀 훅
│   │   │   ├── useAuth.ts
│   │   │   ├── useDebounce.ts
│   │   │   ├── useLocalStorage.ts
│   │   │   └── useApi.ts
│   │   ├── 📁 utils/                     # 유틸리티 함수
│   │   │   ├── format.ts                 # 포맷팅 함수
│   │   │   ├── validation.ts             # 유효성 검사
│   │   │   ├── constants.ts              # 상수
│   │   │   └── helpers.ts                # 헬퍼 함수
│   │   └── 📁 types/                     # TypeScript 타입 정의
│   │       ├── auth.ts
│   │       ├── expert.ts
│   │       ├── project.ts
│   │       ├── recommendation.ts
│   │       └── api.ts
│   │
│   ├── 📁 styles/                        # 스타일시트
│   │   ├── globals.css                   # 전역 스타일
│   │   └── components.css                # 컴포넌트 스타일
│   │
│   ├── 📁 public/                        # 정적 파일
│   │   ├── icons/
│   │   ├── images/
│   │   └── favicon.ico
│   │
│   ├── next.config.js                    # Next.js 설정
│   ├── tailwind.config.js                # Tailwind CSS 설정
│   ├── package.json                      # 의존성 관리
│   └── tsconfig.json                     # TypeScript 설정
│
│
├── 📁 backend/                           # FastAPI 백엔드 애플리케이션
│   ├── 📁 app/                           # 메인 애플리케이션
│   │   ├── 📁 api/                       # API 라우터
│   │   │   ├── 📁 v1/                    # API v1 엔드포인트
│   │   │   │   ├── 📁 experts/           # 전문가 관련 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py         # 전문가 CRUD 라우터
│   │   │   │   │   ├── schemas.py        # Pydantic 스키마
│   │   │   │   │   └── dependencies.py   # 의존성 주입
│   │   │   │   ├── 📁 projects/          # 프로젝트 관련 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── schemas.py
│   │   │   │   │   └── dependencies.py
│   │   │   │   ├── 📁 recommendations/   # 추천 관련 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── schemas.py
│   │   │   │   │   └── matching.py       # 매칭 로직
│   │   │   │   ├── 📁 reports/           # 보고서 관련 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── schemas.py
│   │   │   │   │   └── generator.py      # PDF 생성 로직
│   │   │   │   ├── 📁 vectors/           # 벡터 검색 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── schemas.py
│   │   │   │   │   └── search.py         # FAISS 검색 로직
│   │   │   │   ├── 📁 auth/              # 인증 관련 API
│   │   │   │   │   ├── __init__.py
│   │   │   │   │   ├── router.py
│   │   │   │   │   ├── schemas.py
│   │   │   │   │   └── jwt.py            # JWT 토큰 처리
│   │   │   │   └── __init__.py
│   │   │   └── __init__.py
│   │   │
│   │   ├── 📁 core/                      # 핵심 설정 및 공통 기능
│   │   │   ├── __init__.py
│   │   │   ├── config.py                 # 설정 관리
│   │   │   ├── security.py               # 보안 관련 함수
│   │   │   ├── database.py               # 데이터베이스 연결
│   │   │   ├── redis.py                  # Redis 연결
│   │   │   ├── logging.py                # 로깅 설정
│   │   │   └── exceptions.py             # 커스텀 예외
│   │   │
│   │   ├── 📁 models/                    # SQLAlchemy 모델
│   │   │   ├── __init__.py
│   │   │   ├── base.py                   # 베이스 모델 클래스
│   │   │   ├── user.py                   # 사용자 모델
│   │   │   ├── organization.py           # 조직 모델
│   │   │   ├── expert.py                 # 전문가 모델
│   │   │   ├── project.py                # 프로젝트 모델
│   │   │   ├── tag.py                    # 태그 모델
│   │   │   ├── verification.py           # 검증 모델
│   │   │   ├── embedding.py              # 임베딩 모델
│   │   │   ├── matching.py               # 매칭 모델
│   │   │   └── report.py                 # 보고서 모델
│   │   │
│   │   ├── 📁 schemas/                   # Pydantic 스키마
│   │   │   ├── __init__.py
│   │   │   ├── base.py                   # 베이스 스키마
│   │   │   ├── user.py                   # 사용자 스키마
│   │   │   ├── expert.py                 # 전문가 스키마
│   │   │   ├── project.py                # 프로젝트 스키마
│   │   │   ├── recommendation.py         # 추천 스키마
│   │   │   ├── report.py                 # 보고서 스키마
│   │   │   └── vector.py                 # 벡터 관련 스키마
│   │   │
│   │   ├── 📁 services/                  # 비즈니스 로직 서비스
│   │   │   ├── __init__.py
│   │   │   ├── 📁 expert/                # 전문가 서비스
│   │   │   │   ├── __init__.py
│   │   │   │   ├── expert_service.py     # 전문가 CRUD
│   │   │   │   ├── skill_service.py      # 스킬 관리
│   │   │   │   └── verification_service.py # 검증 관리
│   │   │   ├── 📁 project/               # 프로젝트 서비스
│   │   │   │   ├── __init__.py
│   │   │   │   ├── project_service.py    # 프로젝트 CRUD
│   │   │   │   └── requirements_service.py # 요구사항 관리
│   │   │   ├── 📁 recommendation/        # 추천 서비스
│   │   │   │   ├── __init__.py
│   │   │   │   ├── matching_engine.py    # 매칭 엔진
│   │   │   │   ├── scoring_service.py    # 점수 계산
│   │   │   │   ├── filter_service.py     # 필터링 서비스
│   │   │   │   └── explanation_service.py # 설명 생성
│   │   │   ├── 📁 ai/                    # AI 관련 서비스
│   │   │   │   ├── __init__.py
│   │   │   │   ├── embedding_service.py  # 임베딩 생성
│   │   │   │   ├── vector_service.py     # 벡터 검색
│   │   │   │   ├── llm_service.py        # LLM 호출
│   │   │   │   └── faiss_manager.py      # FAISS 인덱스 관리
│   │   │   ├── 📁 report/                # 보고서 서비스
│   │   │   │   ├── __init__.py
│   │   │   │   ├── pdf_service.py        # PDF 생성
│   │   │   │   ├── chart_service.py      # 차트 생성
│   │   │   │   └── template_service.py   # 템플릿 관리
│   │   │   └── auth_service.py           # 인증 서비스
│   │   │
│   │   ├── 📁 tasks/                     # Celery 백그라운드 작업
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py             # Celery 설정
│   │   │   ├── embedding_tasks.py        # 임베딩 생성 작업
│   │   │   ├── recommendation_tasks.py   # 추천 생성 작업
│   │   │   ├── report_tasks.py           # 보고서 생성 작업
│   │   │   └── maintenance_tasks.py      # 유지보수 작업
│   │   │
│   │   ├── 📁 utils/                     # 유틸리티 함수
│   │   │   ├── __init__.py
│   │   │   ├── text_processing.py        # 텍스트 전처리
│   │   │   ├── validators.py             # 유효성 검사
│   │   │   ├── formatters.py             # 데이터 포맷팅
│   │   │   ├── encryption.py             # 암호화/복호화
│   │   │   └── helpers.py                # 일반 헬퍼 함수
│   │   │
│   │   └── main.py                       # FastAPI 애플리케이션 진입점
│   │
│   ├── 📁 alembic/                       # 데이터베이스 마이그레이션
│   │   ├── versions/                     # 마이그레이션 파일
│   │   ├── env.py                        # Alembic 환경 설정
│   │   └── alembic.ini                   # Alembic 설정
│   │
│   ├── 📁 tests/                         # 테스트
│   │   ├── 📁 api/                       # API 테스트
│   │   │   ├── test_experts.py
│   │   │   ├── test_projects.py
│   │   │   ├── test_recommendations.py
│   │   │   └── test_auth.py
│   │   ├── 📁 services/                  # 서비스 테스트
│   │   │   ├── test_expert_service.py
│   │   │   ├── test_matching_engine.py
│   │   │   └── test_vector_service.py
│   │   ├── 📁 utils/                     # 유틸리티 테스트
│   │   │   └── test_helpers.py
│   │   ├── conftest.py                   # 테스트 설정
│   │   └── __init__.py
│   │
│   ├── requirements.txt                  # Python 의존성
│   ├── Dockerfile                        # Docker 이미지 빌드
│   └── .env.example                      # 환경 변수 예시
│
│
├── 📁 ai-services/                       # AI/ML 마이크로서비스
│   ├── 📁 bge-m3-service/               # BGE-M3 임베딩 서비스
│   │   ├── 📁 app/
│   │   │   ├── main.py                   # FastAPI 서버
│   │   │   ├── embedding.py              # 임베딩 로직
│   │   │   ├── models.py                 # 모델 로딩
│   │   │   └── schemas.py                # 스키마 정의
│   │   ├── requirements.txt
│   │   ├── Dockerfile
│   │   └── model_download.py             # 모델 다운로드 스크립트
│   │
│   ├── 📁 faiss-service/                # FAISS 벡터 검색 서비스
│   │   ├── 📁 app/
│   │   │   ├── main.py                   # FastAPI 서버
│   │   │   ├── vector_search.py          # 벡터 검색 로직
│   │   │   ├── index_manager.py          # 인덱스 관리
│   │   │   └── schemas.py                # 스키마 정의
│   │   ├── 📁 indices/                   # FAISS 인덱스 저장소
│   │   ├── requirements.txt
│   │   └── Dockerfile
│   │
│   └── 📁 bedrock-service/              # AWS Bedrock 연동 서비스
│       ├── 📁 app/
│       │   ├── main.py
│       │   ├── bedrock_client.py         # Bedrock 클라이언트
│       │   ├── prompt_templates.py       # 프롬프트 템플릿
│       │   └── schemas.py
│       ├── requirements.txt
│       └── Dockerfile
│
│
├── 📁 infrastructure/                    # 인프라스트럭처 코드
│   ├── 📁 docker/                       # Docker 설정
│   │   ├── docker-compose.yml            # 개발환경 구성
│   │   ├── docker-compose.prod.yml       # 운영환경 구성
│   │   └── 📁 nginx/                     # Nginx 설정
│   │       └── nginx.conf
│   │
│   ├── 📁 kubernetes/                    # Kubernetes 매니페스트
│   │   ├── 📁 base/                      # 기본 매니페스트
│   │   │   ├── namespace.yaml
│   │   │   ├── configmap.yaml
│   │   │   ├── secret.yaml
│   │   │   └── service.yaml
│   │   ├── 📁 apps/                      # 애플리케이션 배포
│   │   │   ├── frontend-deployment.yaml
│   │   │   ├── backend-deployment.yaml
│   │   │   ├── bge-deployment.yaml
│   │   │   └── faiss-deployment.yaml
│   │   └── 📁 ingress/                   # 인그레스 설정
│   │       └── ingress.yaml
│   │
│   ├── 📁 terraform/                     # Terraform IaC
│   │   ├── 📁 modules/                   # 재사용 모듈
│   │   │   ├── 📁 eks/                   # EKS 클러스터 모듈
│   │   │   ├── 📁 rds/                   # RDS 모듈
│   │   │   ├── 📁 redis/                 # Redis 모듈
│   │   │   └── 📁 s3/                    # S3 모듈
│   │   ├── 📁 environments/              # 환경별 설정
│   │   │   ├── 📁 dev/
│   │   │   │   ├── main.tf
│   │   │   │   └── variables.tf
│   │   │   ├── 📁 staging/
│   │   │   └── 📁 prod/
│   │   └── variables.tf
│   │
│   └── 📁 monitoring/                    # 모니터링 설정
│       ├── 📁 grafana/                   # Grafana 대시보드
│       │   └── dashboards/
│       ├── 📁 prometheus/                # Prometheus 설정
│       │   └── rules.yml
│       └── 📁 elk/                       # ELK 스택 설정
│           ├── elasticsearch.yml
│           ├── logstash.conf
│           └── kibana.yml
│
│
├── 📁 database/                          # 데이터베이스 관련 파일
│   ├── 📁 migrations/                    # SQL 마이그레이션
│   │   ├── 001_initial_schema.sql
│   │   ├── 002_add_experts_tables.sql
│   │   ├── 003_add_projects_tables.sql
│   │   ├── 004_add_matching_tables.sql
│   │   └── 005_add_faiss_integration.sql
│   │
│   ├── 📁 seeds/                         # 시드 데이터
│   │   ├── tag_groups.sql                # 태그 그룹 기본 데이터
│   │   ├── tags.sql                      # 기본 태그 데이터
│   │   ├── sample_experts.sql            # 샘플 전문가 데이터
│   │   └── sample_projects.sql           # 샘플 프로젝트 데이터
│   │
│   ├── 📁 functions/                     # PostgreSQL 함수
│   │   ├── scoring_functions.sql         # 점수 계산 함수
│   │   └── utility_functions.sql         # 유틸리티 함수
│   │
│   └── schema_design.md                  # 데이터베이스 스키마 문서
│
│
├── 📁 docs/                              # 프로젝트 문서
│   ├── 📁 api/                           # API 문서
│   │   ├── openapi.yml                   # OpenAPI 스펙
│   │   ├── authentication.md             # 인증 가이드
│   │   └── endpoints.md                  # 엔드포인트 상세
│   │
│   ├── 📁 architecture/                  # 아키텍처 문서
│   │   ├── system_overview.md            # 시스템 개요
│   │   ├── data_model.md                 # 데이터 모델
│   │   ├── ai_pipeline.md                # AI 파이프라인
│   │   └── security.md                   # 보안 가이드
│   │
│   ├── 📁 deployment/                    # 배포 가이드
│   │   ├── local_development.md          # 로컬 개발 환경
│   │   ├── staging_deployment.md         # 스테이징 배포
│   │   └── production_deployment.md      # 운영 배포
│   │
│   └── 📁 user_guides/                   # 사용자 가이드
│       ├── admin_guide.md                # 관리자 가이드
│       ├── user_manual.md                # 사용자 매뉴얼
│       └── troubleshooting.md            # 문제 해결 가이드
│
│
├── 📁 scripts/                           # 스크립트 모음
│   ├── 📁 setup/                         # 설정 스크립트
│   │   ├── init_database.sh              # 데이터베이스 초기화
│   │   ├── setup_env.sh                  # 환경 설정
│   │   └── install_dependencies.sh       # 의존성 설치
│   │
│   ├── 📁 data/                          # 데이터 처리 스크립트
│   │   ├── import_experts.py             # 전문가 데이터 임포트
│   │   ├── generate_embeddings.py        # 임베딩 일괄 생성
│   │   └── migrate_data.py               # 데이터 마이그레이션
│   │
│   ├── 📁 monitoring/                    # 모니터링 스크립트
│   │   ├── health_check.py               # 헬스 체크
│   │   ├── performance_test.py           # 성능 테스트
│   │   └── backup.sh                     # 백업 스크립트
│   │
│   └── 📁 deployment/                    # 배포 스크립트
│       ├── deploy.sh                     # 배포 스크립트
│       ├── rollback.sh                   # 롤백 스크립트
│       └── update_env.sh                 # 환경 업데이트
│
│
├── 📁 config/                            # 설정 파일
│   ├── 📁 environments/                  # 환경별 설정
│   │   ├── development.yml               # 개발환경 설정
│   │   ├── staging.yml                   # 스테이징 설정
│   │   └── production.yml                # 운영환경 설정
│   │
│   ├── logging.yml                       # 로깅 설정
│   ├── celery_config.py                  # Celery 설정
│   └── nginx.conf                        # Nginx 설정
│
│
├── 📁 .github/                           # GitHub Actions
│   ├── 📁 workflows/                     # CI/CD 워크플로우
│   │   ├── ci.yml                        # 지속적 통합
│   │   ├── cd.yml                        # 지속적 배포
│   │   ├── test.yml                      # 테스트 실행
│   │   └── security_scan.yml             # 보안 스캔
│   │
│   └── 📁 templates/                     # 이슈/PR 템플릿
│       ├── bug_report.md
│       ├── feature_request.md
│       └── pull_request_template.md
│
│
├── 📄 README.md                          # 프로젝트 소개
├── 📄 CHANGELOG.md                       # 변경 이력
├── 📄 LICENSE                            # 라이선스
├── 📄 .gitignore                         # Git 무시 파일
├── 📄 .env.example                       # 환경변수 예시
└── 📄 docker-compose.yml                 # Docker Compose 설정
```

---

## 🔄 시스템 플로우 다이어그램

### 1. 전체 시스템 아키텍처 플로우

```mermaid
flowchart TB
    %% 사용자 레이어
    subgraph "👥 사용자 레이어"
        Client[웹 브라우저]
        Mobile[모바일 앱]
        Admin[관리자 콘솔]
    end
    
    %% 프론트엔드 레이어
    subgraph "🌐 프론트엔드 레이어"
        NextJS[Next.js 애플리케이션]
        subgraph "UI 컴포넌트"
            Dashboard[대시보드]
            ExpertUI[전문가 관리]
            ProjectUI[프로젝트 관리]
            RecommendUI[추천 결과]
            ReportUI[보고서]
        end
    end
    
    %% API 게이트웨이
    subgraph "🚪 API 게이트웨이"
        Gateway[API Gateway]
        Auth[인증/권한]
        RateLimit[속도 제한]
        LoadBalancer[로드 밸런서]
    end
    
    %% 백엔드 서비스 레이어
    subgraph "⚙️ 백엔드 서비스 레이어"
        FastAPI[FastAPI 애플리케이션]
        
        subgraph "비즈니스 모듈"
            ExpertModule[전문가 모듈]
            ProjectModule[프로젝트 모듈]
            RecommendModule[추천 모듈]
            ReportModule[보고서 모듈]
        end
        
        subgraph "공유 서비스"
            AuthService[인증 서비스]
            ValidationService[검증 서비스]
            LoggingService[로깅 서비스]
            MonitoringService[모니터링 서비스]
        end
    end
    
    %% AI/ML 서비스 레이어
    subgraph "🤖 AI/ML 서비스 레이어"
        BGE[BGE-M3 임베딩 서비스]
        FAISS[FAISS 벡터 검색]
        Bedrock[AWS Bedrock Claude]
        MatchingEngine[매칭 엔진]
    end
    
    %% 데이터 레이어
    subgraph "🗄️ 데이터 레이어"
        PostgreSQL[(PostgreSQL)]
        Redis[(Redis 캐시)]
        S3[(S3 스토리지)]
        VectorIndex[(FAISS 인덱스)]
    end
    
    %% 백그라운드 처리
    subgraph "⚡ 백그라운드 처리"
        CeleryWorker[Celery Worker]
        TaskQueue[작업 큐]
        EmbeddingTasks[임베딩 생성]
        RecommendTasks[추천 처리]
        ReportTasks[보고서 생성]
    end
    
    %% 외부 서비스
    subgraph "🌍 외부 서비스"
        EmailService[이메일 서비스]
        NotificationService[알림 서비스]
        FileStorage[파일 스토리지]
    end
    
    %% 연결 관계
    Client --> NextJS
    Mobile --> NextJS
    Admin --> NextJS
    
    NextJS --> Gateway
    Gateway --> Auth
    Gateway --> RateLimit
    Gateway --> LoadBalancer
    LoadBalancer --> FastAPI
    
    FastAPI --> ExpertModule
    FastAPI --> ProjectModule
    FastAPI --> RecommendModule
    FastAPI --> ReportModule
    
    FastAPI --> AuthService
    FastAPI --> ValidationService
    FastAPI --> LoggingService
    FastAPI --> MonitoringService
    
    RecommendModule --> MatchingEngine
    MatchingEngine --> BGE
    MatchingEngine --> FAISS
    MatchingEngine --> Bedrock
    
    FastAPI --> PostgreSQL
    FastAPI --> Redis
    FastAPI --> S3
    
    FAISS --> VectorIndex
    
    FastAPI --> TaskQueue
    TaskQueue --> CeleryWorker
    CeleryWorker --> EmbeddingTasks
    CeleryWorker --> RecommendTasks
    CeleryWorker --> ReportTasks
    
    EmbeddingTasks --> BGE
    RecommendTasks --> MatchingEngine
    ReportTasks --> ReportModule
    
    FastAPI --> EmailService
    FastAPI --> NotificationService
    FastAPI --> FileStorage
```

### 2. 데이터 플로우 다이어그램

```mermaid
flowchart LR
    %% 전문가 데이터 플로우
    subgraph "👨‍💼 전문가 데이터 플로우"
        ExpertReg[전문가 등록]
        ProfileCreate[프로필 생성]
        SkillTag[스킬 태깅]
        DocUpload[문서 업로드]
        FieldVerify[현장 검증]
        EmbedGen[임베딩 생성]
        ProfileActive[프로필 활성화]
    end
    
    %% 프로젝트 데이터 플로우
    subgraph "📋 프로젝트 데이터 플로우"
        ProjectCreate[프로젝트 생성]
        RoleDefine[역할 정의]
        RequirementInput[요구사항 입력]
        TagSelect[태그 선택]
        ConstraintSet[제약조건 설정]
        ReqEmbedGen[요구사항 임베딩 생성]
        RecommendReq[추천 요청]
    end
    
    %% 추천 프로세스 플로우
    subgraph "🎯 추천 프로세스 플로우"
        HardFilter[하드 필터링]
        VectorSearch[벡터 검색]
        QualityScore[품질 점수 계산]
        CompositeScore[종합 점수 계산]
        Ranking[순위 결정]
        ExplanationGen[설명 생성]
        ResultCache[결과 캐싱]
    end
    
    %% 보고서 생성 플로우
    subgraph "📊 보고서 생성 플로우"
        ResultSelect[결과 선택]
        TemplateSelect[템플릿 선택]
        DataAggregation[데이터 집계]
        VisualizationGen[시각화 생성]
        PDFRender[PDF 렌더링]
        ReportStore[보고서 저장]
        Sharing[공유 링크 생성]
    end
    
    %% 플로우 연결
    ExpertReg --> ProfileCreate --> SkillTag --> DocUpload --> FieldVerify --> EmbedGen --> ProfileActive
    
    ProjectCreate --> RoleDefine --> RequirementInput --> TagSelect --> ConstraintSet --> ReqEmbedGen --> RecommendReq
    
    RecommendReq --> HardFilter --> VectorSearch --> QualityScore --> CompositeScore --> Ranking --> ExplanationGen --> ResultCache
    
    ResultCache --> ResultSelect --> TemplateSelect --> DataAggregation --> VisualizationGen --> PDFRender --> ReportStore --> Sharing
```

### 3. AI/ML 파이프라인 플로우

```mermaid
flowchart TB
    %% 입력 데이터
    subgraph "📥 입력 데이터"
        ExpertText[전문가 프로필 텍스트]
        ProjectText[프로젝트 요구사항 텍스트]
        VerificationData[현장 검증 데이터]
    end
    
    %% 전처리
    subgraph "🔧 전처리"
        TextClean[텍스트 정제]
        Normalize[정규화]
        Tokenize[토큰화]
        LanguageDetect[언어 감지]
    end
    
    %% 임베딩 생성
    subgraph "🧠 임베딩 생성"
        BGEModel[BGE-M3 모델]
        EmbeddingGen[임베딩 생성]
        DimensionReduce[차원 축소]
        Normalize2[벡터 정규화]
    end
    
    %% 벡터 인덱싱
    subgraph "📇 벡터 인덱싱"
        FAISSIndex[FAISS 인덱스]
        IndexBuild[인덱스 구축]
        IndexOptimize[인덱스 최적화]
        IndexStore[인덱스 저장]
    end
    
    %% 유사도 검색
    subgraph "🔍 유사도 검색"
        QueryVector[쿼리 벡터]
        SimilaritySearch[유사도 검색]
        CandidateFilter[후보 필터링]
        RankedResults[순위 결과]
    end
    
    %% 품질 점수 계산
    subgraph "📊 품질 점수 계산"
        VerificationScore[검증 점수]
        RecencyWeight[최신성 가중치]
        ConfidenceScore[신뢰도 점수]
        QualityAggregate[품질 점수 집계]
    end
    
    %% 종합 점수 및 설명
    subgraph "🎯 종합 점수 및 설명"
        WeightedScore[가중 점수 계산]
        FinalRanking[최종 순위]
        BedrockLLM[AWS Bedrock Claude]
        ExplanationGen[설명 생성]
        HighlightExtract[강점/위험 요소 추출]
    end
    
    %% 출력
    subgraph "📤 출력"
        RankedExperts[순위별 전문가 목록]
        ScoreBreakdown[점수 분석]
        Explanations[추천 이유 설명]
        Visualizations[시각화 데이터]
    end
    
    %% 플로우 연결
    ExpertText --> TextClean
    ProjectText --> TextClean
    VerificationData --> VerificationScore
    
    TextClean --> Normalize --> Tokenize --> LanguageDetect
    
    LanguageDetect --> BGEModel --> EmbeddingGen --> DimensionReduce --> Normalize2
    
    Normalize2 --> FAISSIndex
    FAISSIndex --> IndexBuild --> IndexOptimize --> IndexStore
    
    IndexStore --> QueryVector --> SimilaritySearch --> CandidateFilter --> RankedResults
    
    VerificationScore --> RecencyWeight --> ConfidenceScore --> QualityAggregate
    
    RankedResults --> WeightedScore
    QualityAggregate --> WeightedScore
    WeightedScore --> FinalRanking
    
    FinalRanking --> BedrockLLM --> ExplanationGen --> HighlightExtract
    
    FinalRanking --> RankedExperts
    WeightedScore --> ScoreBreakdown
    ExplanationGen --> Explanations
    HighlightExtract --> Visualizations
```

### 4. 사용자 인터랙션 플로우

```mermaid
sequenceDiagram
    participant User as 👤 사용자
    participant Frontend as 🌐 프론트엔드
    participant API as 🚪 API Gateway
    participant Backend as ⚙️ 백엔드
    participant AI as 🤖 AI 서비스
    participant DB as 🗄️ 데이터베이스
    participant Queue as ⚡ 작업 큐
    
    %% 로그인 프로세스
    User->>Frontend: 로그인 요청
    Frontend->>API: 인증 요청
    API->>Backend: JWT 토큰 검증
    Backend->>DB: 사용자 정보 조회
    DB-->>Backend: 사용자 데이터
    Backend-->>API: 인증 성공
    API-->>Frontend: 토큰 발급
    Frontend-->>User: 대시보드 표시
    
    %% 프로젝트 생성 및 추천 요청
    User->>Frontend: 프로젝트 생성
    Frontend->>API: 프로젝트 데이터 전송
    API->>Backend: 프로젝트 생성 요청
    Backend->>DB: 프로젝트 저장
    
    User->>Frontend: 요구사항 입력
    Frontend->>API: 요구사항 데이터
    API->>Backend: 요구사항 처리
    Backend->>Queue: 임베딩 생성 작업 큐
    Queue->>AI: 텍스트 임베딩 요청
    AI-->>Queue: 임베딩 벡터
    Queue->>DB: 임베딩 저장
    
    User->>Frontend: 추천 요청
    Frontend->>API: 추천 생성 요청
    API->>Backend: 추천 프로세스 시작
    Backend->>Queue: 추천 작업 큐
    
    %% 추천 프로세스 (백그라운드)
    Queue->>Backend: 하드 필터링
    Backend->>DB: 전문가 필터링 쿼리
    DB-->>Backend: 필터링된 전문가 목록
    
    Queue->>AI: 벡터 유사도 검색
    AI-->>Queue: 유사도 점수
    
    Queue->>Backend: 품질 점수 계산
    Backend->>DB: 검증 데이터 조회
    DB-->>Backend: 검증 점수
    
    Queue->>Backend: 종합 점수 계산
    Queue->>AI: 설명 생성 요청
    AI-->>Queue: 추천 설명
    
    Queue->>DB: 추천 결과 저장
    Queue-->>Backend: 처리 완료 알림
    Backend-->>Frontend: 실시간 업데이트
    Frontend-->>User: 추천 결과 표시
    
    %% 보고서 생성
    User->>Frontend: 보고서 생성 요청
    Frontend->>API: 보고서 생성 요청
    API->>Backend: 보고서 처리
    Backend->>Queue: 보고서 생성 작업
    Queue->>Backend: PDF 생성
    Backend->>DB: 보고서 메타데이터 저장
    Backend-->>Frontend: 보고서 링크
    Frontend-->>User: 다운로드 링크 제공
```

---

이 문서는 CommuniLab AI 전문가 추천 시스템의 완전한 아키텍처 구조를 제시하며, 개발팀이 시스템을 구축하고 유지보수하는 데 필요한 모든 정보를 포함하고 있습니다.