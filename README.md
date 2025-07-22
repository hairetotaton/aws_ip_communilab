# Samsung Card TapTapO Application - Version 5.0 (2022-07-22)

## 개요
삼성카드 TapTapO 카드 신청 시스템입니다. AI 기반으로 고객의 카드 신청을 도와드립니다.

## 시스템 요구사항
- Docker 20.10 이상
- Docker Compose 2.0 이상
- 8GB 이상의 RAM 권장

## 배포 방법

### 1. 환경 설정
```bash
# .env 파일 생성
cp .env.example .env

# .env 파일을 편집하여 AWS 인증 정보 입력
# AWS_ACCESS_KEY_ID=your_access_key
# AWS_SECRET_ACCESS_KEY=your_secret_key
# AWS_DEFAULT_REGION=us-east-1
```

### 2. Docker 컨테이너 빌드 및 실행
```bash
# 컨테이너 빌드 및 실행
docker-compose up -d --build

# 로그 확인
docker-compose logs -f
```

### 3. 서비스 접속
- 프론트엔드: http://localhost:3000
- 백엔드 API: http://localhost:8000
- API 문서: http://localhost:8000/docs

## 주요 기능
1. 다국어 지원 (한국어, 영어, 중국어)
2. AI 기반 신분증 인식
3. 얼굴 인증
4. 은행/보험 서류 자동 분석
5. 실시간 채팅 인터페이스

## 서비스 관리

### 서비스 중지
```bash
docker-compose down
```

### 서비스 재시작
```bash
docker-compose restart
```

### 개별 서비스 재시작
```bash
docker-compose restart backend  # 백엔드만 재시작
docker-compose restart frontend # 프론트엔드만 재시작
```

## 문제 해결

### 포트 충돌 시
기본 포트(3000, 8000)가 사용 중인 경우 docker-compose.yml 파일에서 포트를 변경하세요.

## 기술 스택
- Frontend: React, TypeScript, Tailwind CSS
- Backend: FastAPI, Python 3.11
- AI: AWS Bedrock (Claude Sonnet)
- Database: SQLite (세션 관리)
- Container: Docker, Docker Compose