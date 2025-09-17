# CommuniLab Docker 개발 환경

.PHONY: dev build rebuild-frontend rebuild-backend logs clean stop

# 개발 환경 시작
dev:
	docker network create communilab-network || true
	docker run -d --name communilab-backend --network communilab-network -p 8080:8080 communilab-backend-api || true
	docker run -d --name communilab-frontend --network communilab-network -p 3000:80 communilab-frontend || true
	@echo "✅ 개발 환경 시작 완료!"
	@echo "🌐 프론트엔드: http://localhost:3000" 
	@echo "🔗 백엔드 API: http://localhost:8080"

# 전체 재빌드
build:
	docker-compose -f docker-compose.dev.yml build
	docker-compose -f docker-compose.dev.yml up -d
	@echo "✅ 전체 재빌드 완료!"

# 프론트엔드만 재빌드
rebuild-frontend:
	@echo "🔄 프론트엔드 재빌드 중..."
	docker stop communilab-frontend || true
	docker rm communilab-frontend || true
	cd frontend/client-portal && npm run build
	docker build -t communilab-frontend ./frontend/client-portal
	docker run -d --name communilab-frontend --network communilab-network -p 3000:80 communilab-frontend
	@echo "✅ 프론트엔드 재빌드 완료!"

# 백엔드만 재빌드  
rebuild-backend:
	@echo "🔄 백엔드 재빌드 중..."
	docker stop communilab-backend || true
	docker rm communilab-backend || true
	docker build -t communilab-backend-api ./backend/api
	docker run -d --name communilab-backend --network communilab-network -p 8080:8080 communilab-backend-api
	@echo "✅ 백엔드 재빌드 완료!"

# 로그 확인
logs:
	docker logs -f communilab-frontend &
	docker logs -f communilab-backend

# 컨테이너 중지
stop:
	docker stop communilab-frontend communilab-backend || true
	docker rm communilab-frontend communilab-backend || true
	@echo "⏹️ 개발 환경 중지 완료"

# 정리 (컨테이너 + 이미지 삭제)
clean:
	docker-compose -f docker-compose.dev.yml down --rmi all
	@echo "🧹 정리 완료"

# 도움말
help:
	@echo "CommuniLab Docker 개발 명령어:"
	@echo "  make dev              - 개발 환경 시작"
	@echo "  make build            - 전체 재빌드" 
	@echo "  make rebuild-frontend - 프론트엔드만 재빌드"
	@echo "  make rebuild-backend  - 백엔드만 재빌드"
	@echo "  make logs            - 로그 확인"
	@echo "  make stop            - 개발 환경 중지"
	@echo "  make clean           - 정리 (컨테이너+이미지 삭제)"