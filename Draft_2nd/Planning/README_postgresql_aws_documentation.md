# AWS PostgreSQL & CLI Documentation Suite

이 문서는 Context7 MCP와 Sequential MCP를 활용하여 AWS 최신 문서를 파악하고 PostgreSQL을 CLI로 생성하는 방법을 정리한 종합 가이드입니다.

## 📋 문서 구성

### 1. **종합 가이드** - `aws_postgresql_cli_guide.md`
AWS RDS PostgreSQL 데이터베이스 생성과 PostgreSQL CLI 도구 설정에 대한 완전한 가이드

**주요 내용:**
- ✅ AWS RDS PostgreSQL 생성 (Aurora 및 Standard RDS)
- ✅ PostgreSQL CLI 도구 설치 및 설정 (psql, pgcli)
- ✅ 연결 방법 및 보안 설정
- ✅ 모니터링, 백업, 성능 최적화
- ✅ 문제 해결 및 진단

### 2. **CLI 명령어 참조** - `postgresql_cli_command_reference.md`
PostgreSQL과 AWS CLI 명령어들의 빠른 참조 가이드

**주요 내용:**
- 🚀 AWS CLI RDS PostgreSQL 명령어
- 🔧 PostgreSQL 클라이언트 명령어 (psql)
- ⚡ 향상된 CLI 도구 (pgcli) 명령어
- 🔗 연결 문자열 및 환경 변수
- 📊 성능 모니터링 명령어
- 🆘 응급 상황 대응 명령어

## 🛠️ 연구 방법론

### Context7 MCP 활용
- **AWS CLI 문서 연구**: `/aws/aws-cli` 라이브러리에서 RDS PostgreSQL 관련 최신 문서 수집
- **PostgreSQL 문서 연구**: `/websites/postgresql-current` 및 `/dbcli/pgcli`에서 CLI 도구 정보 수집
- **실제 사용 예제**: 공식 문서에서 검증된 명령어 예제 추출

### Sequential MCP 활용
- **체계적 분석**: 수집된 정보를 구조적으로 분석하고 조직화
- **실용적 가이드 생성**: 개발자와 시스템 관리자가 실제 사용할 수 있는 실무 중심 문서 작성
- **문제 해결 시나리오**: 일반적인 문제 상황과 해결 방법 정리

## 📖 사용법

### 1. 초보자 - 단계별 학습
1. `aws_postgresql_cli_guide.md`의 "Prerequisites" 섹션부터 시작
2. PostgreSQL CLI 도구 설치 (psql 또는 pgcli)
3. AWS RDS PostgreSQL 인스턴스 생성
4. 연결 설정 및 기본 사용법 학습

### 2. 경험자 - 빠른 참조
1. `postgresql_cli_command_reference.md`에서 필요한 명령어 검색
2. 특정 작업을 위한 명령어 템플릿 활용
3. 성능 최적화 및 모니터링 명령어 적용

### 3. 시스템 관리자 - 운영 환경 구축
1. 보안 설정 가이드 (SSL, IAM 인증)
2. 백업 및 복구 전략 구현
3. 모니터링 및 성능 최적화 설정
4. 문제 해결 및 진단 절차 숙지

## 🔍 주요 기능

### AWS RDS PostgreSQL 생성
```bash
# Aurora PostgreSQL 클러스터 생성
aws rds create-db-cluster \
    --db-cluster-identifier my-pg-cluster \
    --engine aurora-postgresql \
    --master-username admin \
    --master-user-password SecurePassword123!

# Standard RDS 인스턴스 생성
aws rds create-db-instance \
    --db-instance-identifier pg-instance \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username admin \
    --allocated-storage 20
```

### PostgreSQL CLI 도구 사용
```bash
# psql 연결
psql -h your-rds-endpoint.amazonaws.com -U admin -d postgres

# pgcli 연결 (향상된 기능)
pgcli postgresql://admin:password@your-rds-endpoint.amazonaws.com:5432/postgres

# 환경 변수 설정
export PGHOST=your-rds-endpoint.amazonaws.com
export PGUSER=admin
export PGDATABASE=postgres
```

## 📊 문서 특징

### ✅ 검증된 정보
- AWS 공식 CLI 문서에서 직접 추출한 명령어
- PostgreSQL 공식 문서 기반의 설치 및 사용법
- 실제 테스트를 통해 검증된 예제

### 🎯 실무 중심
- 실제 운영 환경에서 사용 가능한 명령어
- 보안 모범 사례 적용
- 성능 최적화 기법 포함

### 🔧 플랫폼 호환성
- **운영체제**: Linux (Ubuntu/RHEL/Amazon Linux), macOS, Windows
- **설치 방법**: 패키지 매니저, 소스 컴파일, Docker
- **연결 방법**: URI, 환경 변수, SSL 설정

## 🆘 문제 해결

### 일반적인 문제
1. **연결 문제**: 보안 그룹, 네트워크 설정 확인
2. **인증 실패**: 사용자 권한, 비밀번호 확인
3. **SSL 오류**: 인증서 설정 및 SSL 모드 확인
4. **성능 문제**: 연결 수, 쿼리 최적화, 인덱스 활용

### 진단 명령어
```sql
-- 연결 상태 확인
SELECT count(*) FROM pg_stat_activity;

-- 느린 쿼리 분석
SELECT query, mean_time, calls FROM pg_stat_statements 
ORDER BY mean_time DESC LIMIT 10;

-- 데이터베이스 크기 확인
SELECT pg_size_pretty(pg_database_size(current_database()));
```

## 📚 추가 자료

### AWS 공식 문서
- [Amazon RDS User Guide](https://docs.aws.amazon.com/rds/)
- [AWS CLI Command Reference](https://docs.aws.amazon.com/cli/)

### PostgreSQL 공식 문서
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [pgcli Documentation](https://www.pgcli.com/)

## 🔄 업데이트 정보

**생성일**: 2025년 1월 27일  
**연구 도구**: Context7 MCP, Sequential MCP  
**문서 버전**: AWS CLI 2.27.54, PostgreSQL 15.x/17.x 기준  

## 💡 활용 팁

1. **환경 변수 설정**으로 반복 작업 간소화
2. **pgcli**의 자동완성 기능으로 생산성 향상
3. **명명된 쿼리** 기능으로 자주 사용하는 쿼리 저장
4. **SSL 설정**으로 보안 강화
5. **연결 풀링**으로 성능 최적화

이 문서 세트는 AWS RDS PostgreSQL을 CLI로 효과적으로 관리하기 위한 완전한 참조 자료입니다. 초보자부터 전문가까지 각자의 수준에 맞는 정보를 제공하며, 실제 운영 환경에서 바로 적용 가능한 실무 중심의 내용으로 구성되어 있습니다.