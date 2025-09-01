# Cloud9 외부 접속 설정 가이드

## 🚨 현재 상태
- ✅ 모든 Docker 컨테이너 정상 작동
- ✅ 로컬 접속(localhost) 정상
- ❌ 외부 접속 차단 (Cloud9 보안 설정)

## 🔧 해결 방법

### 방법 1: Cloud9 Preview 사용 (가장 간단)
1. Cloud9 IDE 상단 메뉴 → **Preview**
2. **Preview Running Application** 클릭
3. 주소창에 포트 번호 입력:
   - Frontend: `8080`
   - Admin: `8081`

### 방법 2: EC2 보안 그룹 설정
1. AWS 콘솔 → EC2 → 인스턴스
2. Cloud9 인스턴스 선택
3. 보안 → 보안 그룹 클릭
4. **인바운드 규칙 편집**
5. 다음 규칙 추가:
   ```
   Type: Custom TCP | Port: 8080 | Source: 0.0.0.0/0
   Type: Custom TCP | Port: 3001 | Source: 0.0.0.0/0
   Type: Custom TCP | Port: 8081 | Source: 0.0.0.0/0
   ```
6. 저장

### 방법 3: SSH 터널링 (로컬 PC에서)
```bash
ssh -i your-key.pem -L 8080:localhost:8080 -L 3001:localhost:3001 -L 8081:localhost:8081 ec2-user@[EC2-PUBLIC-IP]
```

## 📍 접속 URL

### Cloud9 Preview URL
- Frontend: `https://[CLOUD9-ID].vfs.cloud9.[REGION].amazonaws.com:8080/client`
- Admin: `https://[CLOUD9-ID].vfs.cloud9.[REGION].amazonaws.com:8080/admin/login`
- API: `https://[CLOUD9-ID].vfs.cloud9.[REGION].amazonaws.com:3001/api/clients`

### EC2 Public IP (보안 그룹 설정 후)
- Frontend: `http://[EC2-PUBLIC-IP]:8080/client`
- Admin: `http://[EC2-PUBLIC-IP]:8080/admin/login`
- API: `http://[EC2-PUBLIC-IP]:3001/api/clients`

## 🔍 문제 해결 체크리스트

- [ ] Docker 컨테이너 실행 확인: `docker ps`
- [ ] 포트 바인딩 확인: `netstat -tulpn | grep -E '8080|3001|8081'`
- [ ] 로컬 접속 테스트: `curl http://localhost:8080`
- [ ] Cloud9 Preview 시도
- [ ] 보안 그룹 규칙 확인
- [ ] 브라우저 캐시 삭제

## 💡 추가 팁

### Beautiful UI 페이지 경로
- 클라이언트 등록: `/client` (InfoPanel + SignUpForm)
- 프로젝트 등록: 클라이언트 등록 후 자동 전환

### 관리자 계정
- Username: `comlab_25!`
- Password: `communilab_admin!2025`

### API 엔드포인트
- 클라이언트 등록: `POST /api/clients`
- 프로젝트 등록: `POST /api/projects`
- 헬스체크: `GET /api/health`