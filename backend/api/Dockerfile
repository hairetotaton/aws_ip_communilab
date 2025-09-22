# CommuniLab Backend API Dockerfile
FROM node:18-alpine

# 작업 디렉토리 설정
WORKDIR /app

# 시스템 패키지 업데이트 및 필수 도구 설치
RUN apk update && apk add --no-cache \
    curl \
    postgresql-client \
    python3 \
    py3-pip \
    && rm -rf /var/cache/apk/*

# Python dependencies
RUN pip3 install --no-cache-dir --break-system-packages boto3 requests

# 패키지 정보 복사 및 의존성 설치
COPY package*.json ./
RUN npm ci --only=production && npm cache clean --force

# 소스 코드 복사
COPY src/ ./src/
COPY public/ ./public/
COPY data/ ./data/
COPY python/ ./python/

# 환경 변수 설정
ENV NODE_ENV=production
ENV PORT=8080

# 헬스체크 설정
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# 비특권 사용자 생성 및 전환
RUN addgroup -g 1001 -S nodejs && \
    adduser -S communilab -u 1001

# 앱 디렉토리 권한 설정
RUN chown -R communilab:nodejs /app
USER communilab

# 포트 노출
EXPOSE 8080

# 애플리케이션 시작
CMD ["node", "src/server.js"]
