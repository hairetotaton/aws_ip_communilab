#!/bin/bash

echo "🔄 프론트엔드 Docker 컨테이너 재빌드 중..."

# 빌드 및 재시작
docker-compose -f docker-compose.dev.yml build communilab-frontend
docker-compose -f docker-compose.dev.yml up -d communilab-frontend

echo "✅ 프론트엔드 재빌드 완료!"
echo "🌐 접속: http://localhost:3000"