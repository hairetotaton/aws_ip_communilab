# 통역 전문가 추천 시스템 PRD (Product Requirements Document)

## 문서 정보
- **프로젝트명**: 통역 전문가 추천 시스템 (Interpreter Recommendation System)

---

## 1. 개요

### 1.1 프로젝트 배경
CommuniLab의 통역 전문가 추천 업무를 AI 기반으로 자동화하여 업무 효율성을 향상시키고, 고객에게 최적의 통역가를 추천하는 시스템을 구축합니다.

### 1.2 목표
- 통역가 추천 소요 시간 80% 단축
- 고객 만족도 95% 이상 달성
- 개인정보 보호 강화
- 데이터 기반 의사결정 지원

---

## 2. 비즈니스 요구사항

### 2.1 문제 정의
- **현재 상황**: 수작업으로 이력서 분석 및 매칭 (평균 2-3시간 소요)
- **문제점**: 
  - 시간 소모적인 수작업 프로세스
  - 주관적 판단에 의한 추천
  - 개인정보 노출 위험
  - 일관성 없는 추천 품질

### 2.2 비즈니스 가치
- **효율성 향상**: 추천 시간 80% 단축
- **품질 개선**: 데이터 기반 객관적 추천
- **리스크 감소**: 개인정보 보호 강화
- **확장성**: 대량 요청 처리 가능

---

## 3. 기능 요구사항

### 3.1 사용자 관리
- **FR-001**: 사용자 로그인/로그아웃
- **FR-002**: 역할 기반 접근 제어 (일반 사용자/관리자)
- **FR-003**: 비밀번호 변경 및 계정 관리
- **FR-004**: 세션 관리 (30분 자동 로그아웃)

### 3.2 프로젝트 요구사항 입력
- **FR-005**: 프로젝트 기본 정보 입력
  - 제목, 기간, 장소
  - 통역 유형 (동시/순차)
  - 언어 페어 선택
- **FR-006**: 전문 분야 선택 (의료, IT, 법률, 비즈니스 등)
- **FR-008**: 특별 요구사항 텍스트 입력

### 3.3 통역가 데이터 관리
- **FR-009**: 통역가 프로필 등록/수정
- **FR-010**: 개인정보 마스킹 처리
  - 이름: 김** 형태
  - 연락처: 010-****-1234 형태
  - 이메일: ***@domain.com 형태
  - 주소: 시/도 + 구/군만 표시
- **FR-011**: 역량 데이터 관리
  - 학력, 경력, 자격증
  - 전문 분야 및 경험
  - 언어 능력 수준
  - 평가 점수

### 3.4 AI 추천 엔진
- **FR-012**: BGE-M3 기반 임베딩 생성
- **FR-013**: FAISS 기반 벡터 유사도 검색
- **FR-014**: 가중치 기반 종합 점수 계산
- **FR-015**: 상위 2명 통역가 선정
- **FR-016**: AWS Bedrock Claude 기반 평가 문장 생성

### 3.5 추천 보고서 생성
- **FR-017**: 일반 사용자용 보고서 (익명화)
  - 마스킹 된 이름 표시 (김** 형태)
  - 레이더 차트 (5개 역량 축)
  - AI 생성 평가 문장
- **FR-018**: 관리자용 보고서 (전체 정보)
  - 실명 및 연락처 표시
  - 상세 이력 정보
- **FR-019**: PDF 내보내기 기능


### 3.6 개인정보 접근 관리
- **FR-021**: 관리자 개인정보 열람 기능
- **FR-022**: 접근 로그 자동 기록


---

## 4. 비기능 요구사항

### 4.1 성능 요구사항
- **NFR-001**: 추천 생성 시간 5초 이내
- **NFR-002**: 임베딩 처리 100개 문서/분
- **NFR-003**: FAISS 벡터 검색 200ms 이내
- **NFR-004**: 동시 사용자 100명 지원

### 4.2 확장성
- **NFR-005**: 통역가 데이터 10,000명 지원
- **NFR-006**: 월 1,000건 추천 처리
- **NFR-007**: 수평적 확장 가능

### 4.3 가용성
- **NFR-008**: 시스템 가용성 99.9%
- **NFR-009**: 계획된 다운타임 월 4시간 이내
- **NFR-010**: 장애 복구 시간 1시간 이내

### 4.4 호환성
- **NFR-011**: Chrome, Firefox, Safari, Edge 지원
- **NFR-012**: 모바일 브라우저 지원
- **NFR-013**: PostgreSQL 15+ 호환
- **NFR-014**: FAISS 인덱스 관리 및 백업

---

## 5. 사용자 인터페이스

### 5.1 화면 구성
```
┌─────────────────────────────────────┐
│              헤더 영역               │
│        (로고, 사용자 정보, 로그아웃)   │
├─────────────────────────────────────┤
│  사이드바  │       메인 콘텐츠        │
│           │                        │
│  - 프로젝트 │  ┌─────────────────────┐ │
│    입력    │  │   프로젝트 정보      │ │
│  - 추천결과 │  │   입력 폼          │ │
│  - 보고서  │  └─────────────────────┘ │
│  - 관리    │                        │
│           │  ┌─────────────────────┐ │
│           │  │   추천 결과 표시     │ │
│           │  │   (레이더 차트)      │ │
│           │  └─────────────────────┘ │
└─────────────────────────────────────┘
```

### 5.2 주요 화면
1. **로그인 화면**: 사용자 인증
2. **대시보드**: 최근 프로젝트 및 통계
3. **프로젝트 입력**: 요구사항 입력 폼
4. **추천 결과**: 2명 통역가 비교 화면
5. **보고서 생성**: PDF 생성 및 발송
6. **관리자 패널**: 통역가 관리 및 시스템 설정

### 5.3 UX/UI 요구사항
- **반응형 디자인**: 데스크톱, 태블릿, 모바일 지원
- **접근성**: WCAG 2.1 AA 준수
- **로딩 시간**: 페이지 로딩 3초 이내
- **다국어**: 한국어, 영어 지원

---

## 6. 기술 사양

### 6.1 시스템 아키텍처
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React/Next.js │    │   FastAPI       │    │   PostgreSQL    │
│   (Frontend)    │◄──►│   (Backend)     │◄──►│                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                              ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │      FAISS      │    │   BGE-M3        │
                       │  (Vector DB)    │    │   (Embedding)   │
                       └─────────────────┘    └─────────────────┘
                                                       │
                                                       ▼
                                              ┌─────────────────┐
                                              │   AWS Bedrock   │
                                              │   (Claude)      │
                                              └─────────────────┘
```

### 6.2 기술 스택

#### 6.2.1 프론트엔드
- **Framework**: React 18+ with Next.js 14+
- **Language**: TypeScript
- **UI Library**: Tailwind CSS + shadcn/ui
- **Charts**: Chart.js / Recharts
- **State Management**: Zustand
- **HTTP Client**: Axios

#### 6.2.2 백엔드
- **Framework**: Python FastAPI 0.100+
- **Language**: Python 3.11+
- **ORM**: SQLAlchemy 2.0+
- **Migration**: Alembic
- **Authentication**: JWT + OAuth2
- **API Documentation**: FastAPI Swagger

#### 6.2.3 데이터베이스
- **Main DB**: PostgreSQL 15+
- **Vector DB**: FAISS (Facebook AI Similarity Search)
- **Cache**: Redis 7+
- **Session**: Redis-based sessions

#### 6.2.4 AI/ML
- **LLM**: AWS Bedrock Claude 3 Sonnet/Haiku
- **Embedding**: BGE-M3 (self-hosted) 
- **Vector DB**: FAISS (Facebook AI Similarity Search)
- **Vector Dimension**: 8192
- **Similarity**: Cosine similarity via Inner Product
- **Index Types**: Flat (개발), IVF (운영)

#### 6.2.5 인프라
- **Cloud**: AWS
- **Container**: Docker + ECS/EKS
- **Load Balancer**: AWS ALB
- **Storage**: S3
- **Monitoring**: CloudWatch + Grafana
- **CI/CD**: GitHub Actions

### 6.3 AI/ML 서비스 배포 사양

#### BGE-M3 임베딩 서비스
```yaml
# Docker Compose Example
version: '3.8'
services:
  bge-m3:
    image: bge-m3:latest
    ports:
      - "8000:8000"
    environment:
      - MODEL_NAME=BAAI/bge-m3
      - MAX_LENGTH=512
      - BATCH_SIZE=32
    resources:
      limits:
        memory: 8GB
      requests:
        memory: 4GB
    volumes:
      - ./models:/app/models
```

#### FAISS 벡터 서비스
```yaml
  faiss-service:
    image: faiss-service:latest
    ports:
      - "8001:8001"
    environment:
      - INDEX_TYPE=IVF
      - DIMENSION=8192
      - NLIST=1000
    resources:
      limits:
        memory: 16GB
      requests:
        memory: 8GB
    volumes:
      - ./faiss_indices:/app/indices
```

### 6.4 API 사양
- **REST API**: JSON format
- **Rate Limiting**: 100 requests/minute
- **CORS**: 설정된 도메인만 허용
- **Versioning**: /api/v1/ prefix

---

## 7. 보안 요구사항

### 7.1 인증 및 인가
- **SEC-001**: JWT 기반 인증
- **SEC-002**: Role-based Access Control (RBAC)
- **SEC-003**: 세션 만료 (30분)
- **SEC-004**: 비밀번호 정책 (최소 8자, 특수문자 포함)

### 7.2 데이터 보호
- **SEC-005**: 개인정보 필드 암호화 (AES-256)
- **SEC-006**: 데이터 마스킹 규칙 적용
- **SEC-007**: SQL Injection 방지
- **SEC-008**: XSS 방지

### 7.3 네트워크 보안
- **SEC-009**: HTTPS 강제 사용
- **SEC-010**: API Rate Limiting
- **SEC-011**: IP 화이트리스트 (관리자)
- **SEC-012**: WAF 적용

### 7.4 감사 및 로깅
- **SEC-013**: 개인정보 접근 로그
- **SEC-014**: 시스템 접근 로그
- **SEC-015**: 로그 보관 기간 1년
- **SEC-016**: 로그 무결성 보장

---

## 8. 운영 요구사항

### 8.1 모니터링
- **OPS-001**: 시스템 메트릭 모니터링
- **OPS-002**: 애플리케이션 성능 모니터링 (APM)
- **OPS-003**: 로그 집계 및 분석
- **OPS-004**: 알람 설정 (CPU, 메모리, 응답시간)

### 8.2 백업 및 복구
- **OPS-005**: 일일 데이터베이스 백업
- **OPS-006**: 백업 데이터 7일 보관
- **OPS-007**: 재해 복구 계획 (RTO: 1시간, RPO: 15분)
- **OPS-008**: 백업 복구 테스트 월 1회

### 8.3 배포 및 운영
- **OPS-009**: Blue-Green 배포 지원
- **OPS-010**: 롤백 기능
- **OPS-011**: Health Check 엔드포인트
- **OPS-012**: 설정 관리 (환경별)

---

## 9. 마일스톤

### Phase 1: 기반 구축 (4주)
- **Week 1-2**: 
  - 프로젝트 설정 및 환경 구축
  - 데이터베이스 스키마 설계
  - 기본 인증 시스템 구현
- **Week 3-4**:
  - BGE-M3 모델 배포
  - 기본 API 엔드포인트 구현
  - 프론트엔드 기본 구조

### Phase 2: 핵심 기능 개발 (6주)
- **Week 5-6**:
  - 프로젝트 요구사항 입력 기능
  - 통역가 데이터 관리 기능
- **Week 7-8**:
  - AI 추천 엔진 구현
  - FAISS 벡터 검색 기능
- **Week 9-10**:
  - 보고서 생성 기능
  - 레이더 차트 구현

### Phase 3: 보안 및 완성도 (2주)
- **Week 11**:
  - 개인정보 보호 기능 구현
  - 보안 테스트 및 취약점 보완
- **Week 12**:
  - 사용자 테스트 및 버그 수정
  - 운영 환경 배포 준비




**문서 끝**