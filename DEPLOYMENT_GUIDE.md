# 새 인스턴스에 애플리케이션 배포 가이드

이 문서는 `Communilab_Dev_Project.zip` 파일을 새 인스턴스에 배포하고 실행하는 과정을 안내합니다.

## 1. 사전 준비: Docker 및 필요 도구 설치

먼저, Docker와 Docker Compose, 그리고 `unzip`을 설치해야 합니다. 아래는 Amazon Linux (EC2) 기준의 명령어입니다. 다른 OS를 사용하신다면 해당 OS에 맞는 설치 명령어를 사용해주세요.

### 1-1. `unzip` 설치
```bash
sudo yum update -y
sudo yum install -y unzip
```

### 1-2. Docker 설치 및 실행
```bash
# Docker 설치
sudo yum install -y docker

# Docker 서비스 시작
sudo service docker start

# 매번 sudo를 입력하지 않도록 현재 사용자를 docker 그룹에 추가
sudo usermod -a -G docker $(whoami)
```
> **중요:** `usermod` 명령어 실행 후에는 **로그아웃했다가 다시 로그인**해야 변경 사항이 적용됩니다.

### 1-3. Docker Compose 설치
```bash
# Docker Compose 다운로드 및 실행 권한 부여
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

## 2. 프로젝트 압축 해제

업로드한 zip 파일의 압축을 풉니다.
```bash
unzip Communilab_Dev_Project.zip
```

## 3. 프로젝트 디렉토리로 이동

압축 해제 후 생성된 `Dev` 폴더로 이동합니다. `docker-compose.yml` 파일이 이 폴더 안에 있습니다.
```bash
cd Dev/
```

## 4. Docker 컨테이너 빌드 및 실행

`docker-compose` 명령어를 사용하여 Docker 이미지들을 빌드하고 컨테이너들을 백그라운드에서 실행합니다.
```bash
# --build 옵션으로 이미지를 새로 빌드하고, -d 옵션으로 백그라운드에서 실행합니다.
docker-compose up --build -d
```
> **참고:** 이 과정은 처음 실행 시 이미지를 다운로드하고 빌드하기 때문에 몇 분 정도 소요될 수 있습니다.

## 5. 실행 확인

컨테이너들이 정상적으로 실행되고 있는지 확인합니다.

### 5-1. 컨테이너 상태 확인
```bash
docker-compose ps
```
`communilab-frontend`와 `communilab-backend` 컨테이너의 `State`가 `Up`으로 표시되면 정상입니다.

### 5-2. 애플리케이션 접속
웹 브라우저를 열고 아래 주소로 접속하여 애플리케이션이 보이는지 확인합니다.

`http://<새 인스턴스의 IP 주소>:8080`

## 6. 문제 해결

만약 애플리케이션이 정상적으로 보이지 않는다면, 아래 명령어로 각 컨테이너의 로그를 확인하여 오류의 원인을 파악할 수 있습니다.

```bash
# 프론트엔드 컨테이너 로그 확인
docker-compose logs -f frontend

# 백엔드 컨테이너 로그 확인
docker-compose logs -f backend
```
