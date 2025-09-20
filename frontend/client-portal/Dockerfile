# CommuniLab Frontend Client Portal Dockerfile

# Build stage
FROM node:18-alpine as build-stage

WORKDIR /app

# Build arguments for Cognito configuration
ARG VITE_COGNITO_USER_POOL_ID=us-east-1_8vlHTCU13
ARG VITE_COGNITO_CLIENT_ID=70i8q28rl6arvvh2fvgpb0jmit
ARG VITE_API_URL=/api

# Convert build args to environment variables for Vite
ENV VITE_COGNITO_USER_POOL_ID=$VITE_COGNITO_USER_POOL_ID
ENV VITE_COGNITO_CLIENT_ID=$VITE_COGNITO_CLIENT_ID
ENV VITE_API_URL=$VITE_API_URL

# 패키지 정보 복사 및 의존성 설치
COPY package*.json ./
RUN npm ci && npm cache clean --force

# 소스 코드 복사
COPY . .

# Vite 빌드 실행 (production 모드)
RUN npm run build

# Production stage
FROM nginx:alpine as production-stage

# Nginx 설정 파일 복사
COPY nginx.conf /etc/nginx/nginx.conf

# 빌드된 정적 파일 복사
COPY --from=build-stage /app/dist /usr/share/nginx/html

# 포트 노출
EXPOSE 80

# 헬스체크 설정
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

# Nginx 시작
CMD ["nginx", "-g", "daemon off;"]