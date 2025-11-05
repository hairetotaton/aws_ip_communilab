# CommuniLab Backend API Dockerfile
FROM node:18-bullseye

# 작업 디렉토리 설정
WORKDIR /app

# 시스템 패키지 업데이트 및 필수 도구 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    postgresql-client \
    python3 \
    python3-pip \
    chromium \
    fonts-noto-cjk \
    fonts-noto-color-emoji \
    libnss3 \
    && rm -rf /var/lib/apt/lists/*

# Puppeteer 설정
ENV PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
ENV PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
ENV REPORT_PDF_SCALE=0.68
ENV REPORT_PDF_VIEWPORT_WIDTH=1280
ENV REPORT_PDF_VIEWPORT_HEIGHT=720

# Python dependencies
RUN pip3 install --no-cache-dir \
    boto3 \
    requests \
    faiss-cpu \
    langchain-community \
    pandas \
    psycopg2-binary \
    python-docx

# 패키지 정보 복사 및 의존성 설치
COPY package*.json ./
RUN npm ci --only=production && npm cache clean --force

# 소스 코드 복사
COPY src/ ./src/
COPY public/ ./public/
COPY data/ ./data/
COPY python/ ./python/
COPY prompts/ ./prompts/
COPY templates/ ./templates/

# 환경 변수 설정
ENV NODE_ENV=production
ENV PORT=8080

# 헬스체크 설정
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# 비특권 사용자 생성 및 전환
RUN groupadd -g 1001 nodejs && \
    useradd -m -u 1001 -g nodejs communilab

# 앱 디렉토리 권한 설정
RUN chown -R communilab:nodejs /app
USER communilab

# 포트 노출
EXPOSE 8080

# 애플리케이션 시작
CMD ["node", "src/server.js"]
