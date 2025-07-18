# Samsung Card AI Application - AWS EC2 Deployment

## 빠른 시작

### 1. EC2 인스턴스 준비
- Ubuntu 22.04 LTS
- t3.medium 이상
- 보안 그룹: 3000, 8000, 22 포트 오픈

### 2. EC2에 파일 업로드
```bash
# 압축
tar -czf samsung-card-app.tar.gz *

# 업로드
scp -i your-key.pem samsung-card-app.tar.gz ubuntu@ec2-ip:/home/ubuntu/

# EC2에서 압축 해제
ssh -i your-key.pem ubuntu@ec2-ip
tar -xzf samsung-card-app.tar.gz
```

### 3. Docker 설치 (EC2에서)
```bash
sudo apt update
sudo apt install -y docker.io docker-compose
sudo usermod -aG docker $USER
# 재로그인 필요
```

### 4. 환경 설정
```bash
# AWS 자격 증명 설정
cp backend/.env.example backend/.env
nano backend/.env  # AWS 키 입력

# EC2 IP로 docker-compose.yml 수정
EC2_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)
sed -i "s|REACT_APP_API_URL=.*|REACT_APP_API_URL=http://${EC2_IP}:8000|g" docker-compose.yml
```

### 5. 실행
```bash
docker-compose up -d --build
```

### 6. 접속
- 프론트엔드: http://[EC2-PUBLIC-IP]:3000
- 백엔드 API: http://[EC2-PUBLIC-IP]:8000

## 문제 해결

### 로그 확인
```bash
docker-compose logs -f
```

### 컨테이너 재시작
```bash
docker-compose restart
```

### 전체 재빌드
```bash
docker-compose down
docker-compose up -d --build
```