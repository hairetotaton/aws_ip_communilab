#!/bin/bash
# CommuniLab Docker Build Script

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

# Check if Docker is installed and running
check_docker() {
    log_info "Docker 설치 및 실행 상태 확인 중..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker가 설치되지 않았습니다."
        log_info "Docker 설치 가이드: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    if ! docker info &> /dev/null; then
        log_error "Docker 데몬이 실행되지 않았습니다."
        log_info "Docker를 시작해주세요: sudo systemctl start docker"
        exit 1
    fi
    
    log_success "Docker가 정상적으로 실행 중입니다."
}

# Check if Docker Compose is available
check_docker_compose() {
    log_info "Docker Compose 확인 중..."
    
    if docker compose version &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker compose"
        log_success "Docker Compose (Compose V2) 사용 가능"
    elif command -v docker-compose &> /dev/null; then
        DOCKER_COMPOSE_CMD="docker-compose"
        log_success "Docker Compose (Legacy) 사용 가능"
    else
        log_error "Docker Compose를 찾을 수 없습니다."
        exit 1
    fi
}

# Build images
build_images() {
    log_info "Docker 이미지 빌드 시작..."
    
    # Set build context
    cd "$(dirname "$0")/.."
    
    # Build backend
    log_info "백엔드 API 이미지 빌드 중..."
    docker build -t communilab-backend:latest ./backend/api
    log_success "백엔드 이미지 빌드 완료"
    
    # Build frontend (need to install dependencies first)
    log_info "프론트엔드 의존성 설치 중..."
    cd frontend/client-portal
    if [ ! -d "node_modules" ]; then
        npm install
    fi
    cd ../..
    
    log_info "프론트엔드 이미지 빌드 중..."
    docker build -t communilab-frontend:latest ./frontend/client-portal
    log_success "프론트엔드 이미지 빌드 완료"
}

# Show image sizes
show_images() {
    log_info "빌드된 이미지 목록:"
    docker images | grep communilab || log_warning "CommuniLab 이미지를 찾을 수 없습니다."
}

# Main execution
main() {
    log_info "🚀 CommuniLab Docker 빌드 스크립트 시작"
    log_info "======================================"
    
    check_docker
    check_docker_compose
    build_images
    show_images
    
    log_success "🎉 모든 이미지 빌드가 완료되었습니다!"
    log_info "다음 명령어로 서비스를 시작할 수 있습니다:"
    log_info "  ${DOCKER_COMPOSE_CMD} up -d"
}

# Execute main function
main "$@"