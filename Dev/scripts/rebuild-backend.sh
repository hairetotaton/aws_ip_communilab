#!/bin/bash

echo "🔄 백엔드 Docker 컨테이너 재빌드 중..."

# 빌드 및 재시작
docker-compose -f docker-compose.dev.yml build communilab-backend  
docker-compose -f docker-compose.dev.yml up -d communilab-backend

echo "✅ 백엔드 재빌드 완료!"
echo "🔗 API: http://localhost:8080"