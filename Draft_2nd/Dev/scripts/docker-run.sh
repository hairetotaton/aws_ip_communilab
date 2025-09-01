#!/bin/bash
# CommuniLab Docker Run Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Set working directory
cd "$(dirname "$0")/.."

# Check Docker Compose
check_docker_compose() {
    if docker compose version &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker compose"
    elif command -v docker-compose &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker-compose"
    else
        log_error "Docker Compose를 찾을 수 없습니다."
        exit 1
    fi
}

# Start services
start_services() {
    log_info "CommuniLab 서비스 시작 중..."
    
    # Create logs directory
    mkdir -p logs/backend logs/frontend
    
    # Start services
    ${DOCKER_COMPOSE_CMD} up -d
    
    log_info "서비스 상태 확인 중..."
    sleep 5
    
    # Check service health
    ${DOCKER_COMPOSE_CMD} ps
}

# Wait for services to be healthy
wait_for_health() {
    log_info "서비스 헬스 체크 대기 중..."
    
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        log_info "헬스 체크 시도 $attempt/$max_attempts..."
        
        # Check backend health
        if curl -f http://localhost:8080/health &> /dev/null; then
            log_success "백엔드 서비스가 정상적으로 시작되었습니다!"
            break
        fi
        
        if [ $attempt -eq $max_attempts ]; then
            log_error "서비스가 시작되지 않았습니다. 로그를 확인해주세요."
            ${DOCKER_COMPOSE_CMD} logs --tail=20
            exit 1
        fi
        
        sleep 10
        ((attempt++))
    done
}

# Show service URLs
show_urls() {
    log_success "🎉 CommuniLab 서비스가 성공적으로 시작되었습니다!"
    log_info ""
    log_info "📊 서비스 접속 URL:"
    log_info "  🌐 프론트엔드 (클라이언트 포털): http://localhost"
    log_info "  🔧 백엔드 API: http://localhost:8080"
    log_info "  📋 관리자 대시보드: http://localhost:8080/admin.html"
    log_info "  ❤️  헬스 체크: http://localhost:8080/health"
    log_info ""
    log_info "📝 유용한 명령어:"
    log_info "  로그 확인: ${DOCKER_COMPOSE_CMD} logs -f"
    log_info "  서비스 중지: ${DOCKER_COMPOSE_CMD} down"
    log_info "  서비스 재시작: ${DOCKER_COMPOSE_CMD} restart"
    log_info "  상태 확인: ${DOCKER_COMPOSE_CMD} ps"
}

# Main execution
main() {
    log_info "🚀 CommuniLab Docker 실행 스크립트"
    log_info "====================================="
    
    check_docker_compose
    start_services
    wait_for_health
    show_urls
}

# Handle script arguments
case "${1:-start}" in
    start)
        main
        ;;
    stop)
        log_info "서비스 중지 중..."
        ${DOCKER_COMPOSE_CMD} down
        log_success "모든 서비스가 중지되었습니다."
        ;;
    restart)
        log_info "서비스 재시작 중..."
        ${DOCKER_COMPOSE_CMD} restart
        wait_for_health
        show_urls
        ;;
    logs)
        ${DOCKER_COMPOSE_CMD} logs -f
        ;;
    status)
        ${DOCKER_COMPOSE_CMD} ps
        ;;
    *)
        echo "사용법: $0 {start|stop|restart|logs|status}"
        echo "  start   - 서비스 시작 (기본값)"
        echo "  stop    - 서비스 중지"
        echo "  restart - 서비스 재시작"
        echo "  logs    - 실시간 로그 확인"
        echo "  status  - 서비스 상태 확인"
        exit 1
        ;;
esac