#!/bin/bash

# 개발 동기화 스크립트
# 파일 변경 감지하여 Docker 컨테이너 자동 재빌드

echo "🚀 CommuniLab 개발 동기화 시작..."

# 현재 디렉토리 확인
if [ ! -f "./docker-compose.dev.yml" ]; then
    echo "❌ docker-compose.dev.yml을 찾을 수 없습니다. 올바른 디렉토리에서 실행하세요."
    exit 1
fi

# 함수 정의
rebuild_frontend() {
    echo "🔄 프론트엔드 재빌드 중..."
    docker-compose -f docker-compose.dev.yml build communilab-frontend
    docker-compose -f docker-compose.dev.yml up -d communilab-frontend
    echo "✅ 프론트엔드 재빌드 완료"
}

rebuild_backend() {
    echo "🔄 백엔드 재빌드 중..."  
    docker-compose -f docker-compose.dev.yml build communilab-backend
    docker-compose -f docker-compose.dev.yml up -d communilab-backend
    echo "✅ 백엔드 재빌드 완료"
}

# 파일 변경 감지 및 자동 재빌드
echo "👀 파일 변경 감지 시작..."
echo "프론트엔드: ./frontend/client-portal/src"
echo "백엔드: ./backend/api/src"
echo ""
echo "변경사항이 감지되면 자동으로 Docker 컨테이너를 재빌드합니다."
echo "중지하려면 Ctrl+C를 누르세요."
echo ""

# 초기 빌드
docker-compose -f docker-compose.dev.yml up -d

# 파일 감시 (inotify 사용)
if command -v inotifywait >/dev/null 2>&1; then
    inotifywait -m -r -e modify,create,delete \
        --include '\.(js|jsx|ts|tsx|json|css|html)$' \
        ./frontend/client-portal/src ./backend/api/src 2>/dev/null |
    while read path action file; do
        echo "📝 파일 변경 감지: $path$file ($action)"
        
        if [[ $path == *"frontend"* ]]; then
            rebuild_frontend
        elif [[ $path == *"backend"* ]]; then
            rebuild_backend
        fi
    done
else
    echo "⚠️  inotifywait이 설치되지 않았습니다."
    echo "💡 수동으로 다음 명령을 실행하세요:"
    echo "   - 프론트엔드 재빌드: ./scripts/rebuild-frontend.sh"
    echo "   - 백엔드 재빌드: ./scripts/rebuild-backend.sh"
fi