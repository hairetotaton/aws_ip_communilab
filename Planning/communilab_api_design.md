# CommuniLab AI 전문가 추천 시스템 API 설계

이 문서는 CommuniLab AI 전문가 추천 시스템의 API 엔드포인트 설계에 관한 상세 내용을 담고 있습니다. API는 시스템의 핵심 기능에 접근하기 위한 일관되고 안전한 방법을 제공합니다.

## API 설계 원칙

1. **RESTful 설계**: 표준 HTTP 메소드와 상태 코드 사용
2. **버전 관리**: API 버전을 URL에 명시하여 향후 호환성 보장
3. **일관된 응답 형식**: 모든 엔드포인트에서 일관된 JSON 응답 형식 유지
4. **상세한 오류 처리**: 명확한 오류 코드와 메시지 제공
5. **페이지네이션**: 대량의 데이터를 효율적으로 처리하기 위한 표준 페이지네이션 지원
6. **필드 선택**: 필요한 필드만 요청할 수 있는 기능 제공
7. **HATEOAS**: 관련 리소스에 대한 링크 제공

## API 기본 구조

```
https://api.communilab.ai/v1/[리소스]
```

### 공통 헤더

**요청 헤더**:
```
Accept: application/json
Content-Type: application/json
```

**응답 헤더**:
```
Content-Type: application/json
```

### 공통 응답 형식

**성공 응답**:
```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 100
    },
    "timestamp": "2023-08-14T10:30:00Z"
  },
  "links": {
    "self": "https://api.communilab.ai/v1/experts?page=1",
    "next": "https://api.communilab.ai/v1/experts?page=2"
  }
}
```

**오류 응답**:
```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested expert was not found",
    "details": {
      "id": "invalid-expert-id"
    }
  },
  "meta": {
    "timestamp": "2023-08-14T10:30:00Z"
  }
}
```

## 주요 API 엔드포인트

### 1. 전문가 관리 API

전문가 프로필과 관련 데이터를 관리하는 API 엔드포인트

#### 1.1 전문가 CRUD 작업

**전문가 목록 조회**
- **GET** `/v1/experts`
- **쿼리 파라미터**: 
  - `page`: 페이지 번호 (기본값: 1)
  - `limit`: 페이지당 항목 수 (기본값: 20, 최대: 100)
  - `fields`: 반환할 필드 (예: `name,skills,languages`)
  - `sort`: 정렬 필드 (예: `created_at:desc`)
  - `filter`: 필터링 조건 (예: `language=korean&skill=interpretation`)
- **응답**: 전문가 목록과 페이지네이션 메타데이터

```json
{
  "success": true,
  "data": [
    {
      "id": "exp-123",
      "full_name": "김지원",
      "headline": "한영 전문 통역사",
      "languages": ["ko", "en"],
      "location": "서울",
      "rating_avg": 4.8,
      "verified_status": "verified"
    },
    ...
  ],
  "meta": {
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 156
    }
  }
}
```

**전문가 상세 조회**
- **GET** `/v1/experts/{expert_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **쿼리 파라미터**:
  - `fields`: 반환할 필드
- **응답**: 전문가 상세 정보

```json
{
  "success": true,
  "data": {
    "id": "exp-123",
    "full_name": "김지원",
    "headline": "한영 전문 통역사",
    "bio": "10년 경력의 국제 컨퍼런스 전문 통역사입니다...",
    "languages": [
      {
        "code": "ko",
        "proficiency": "native",
        "direction": "source"
      },
      {
        "code": "en",
        "proficiency": "professional",
        "direction": "target"
      }
    ],
    "skills": [
      {
        "id": "skill-456",
        "name": "동시통역",
        "proficiency_level": 5,
        "years_used": 10,
        "is_verified": true
      },
      ...
    ],
    "verifications": [
      {
        "id": "ver-789",
        "project": "2023 AI 컨퍼런스",
        "verifier": "김현우",
        "date": "2023-05-20",
        "scores": {
          "linguistic_accuracy": 4.9,
          "domain_knowledge": 4.7,
          "presence": 4.8,
          "reliability": 5.0
        }
      },
      ...
    ],
    "availability": [
      {
        "start_date": "2023-09-01",
        "end_date": "2023-12-31",
        "hours_per_week": 20
      }
    ],
    "rate_cards": [
      {
        "currency": "KRW",
        "rate_type": "daily",
        "amount": 800000
      }
    ],
    "created_at": "2023-01-15T09:30:00Z",
    "updated_at": "2023-08-01T14:20:00Z"
  }
}
```

**전문가 생성**
- **POST** `/v1/experts`
- **요청 본문**: 전문가 정보
- **응답**: 생성된 전문가 정보와 ID

```json
// 요청 본문
{
  "full_name": "박서연",
  "headline": "IT 및 금융 분야 전문 MC",
  "bio": "5년간 다양한 IT 및 금융 행사의 MC를...",
  "languages": [
    {
      "code": "ko",
      "proficiency": "native"
    },
    {
      "code": "en",
      "proficiency": "fluent"
    }
  ],
  "location": "부산",
  "timezone": "Asia/Seoul",
  "remote_ok": true,
  "travel_ok": true
}

// 응답
{
  "success": true,
  "data": {
    "id": "exp-456",
    "full_name": "박서연",
    "headline": "IT 및 금융 분야 전문 MC",
    "created_at": "2023-08-14T10:30:00Z"
  }
}
```

**전문가 업데이트**
- **PUT** `/v1/experts/{expert_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 업데이트할 전문가 정보
- **응답**: 업데이트된 전문가 정보

**전문가 부분 업데이트**
- **PATCH** `/v1/experts/{expert_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 업데이트할 필드만 포함
- **응답**: 업데이트된 전문가 정보

**전문가 삭제**
- **DELETE** `/v1/experts/{expert_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **응답**: 성공 메시지

#### 1.2 전문가 스킬 및 태그 관리

**전문가 스킬 목록**
- **GET** `/v1/experts/{expert_id}/skills`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **응답**: 전문가의 스킬 목록

**전문가 스킬 추가**
- **POST** `/v1/experts/{expert_id}/skills`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 스킬 정보
- **응답**: 추가된 스킬 정보

```json
// 요청 본문
{
  "tag_id": "tag-123",
  "proficiency_level": 4,
  "years_used": 3,
  "last_used_date": "2023-07-15",
  "is_primary": true
}

// 응답
{
  "success": true,
  "data": {
    "id": "skill-789",
    "tag_id": "tag-123",
    "tag_name": "행사 진행",
    "proficiency_level": 4,
    "years_used": 3
  }
}
```

**전문가 스킬 업데이트**
- **PUT** `/v1/experts/{expert_id}/skills/{skill_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
  - `skill_id`: 스킬 ID
- **요청 본문**: 업데이트할 스킬 정보
- **응답**: 업데이트된 스킬 정보

**전문가 스킬 삭제**
- **DELETE** `/v1/experts/{expert_id}/skills/{skill_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
  - `skill_id`: 스킬 ID
- **응답**: 성공 메시지

#### 1.3 전문가 현장 검증 관리

**전문가 검증 데이터 목록**
- **GET** `/v1/experts/{expert_id}/verifications`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **쿼리 파라미터**:
  - `page`: 페이지 번호
  - `limit`: 페이지당 항목 수
- **응답**: 전문가의 검증 데이터 목록

**전문가 검증 데이터 추가**
- **POST** `/v1/experts/{expert_id}/verifications`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 검증 데이터 정보
- **응답**: 추가된 검증 데이터

```json
// 요청 본문
{
  "project_id": "proj-456",
  "verifier_id": "user-789",
  "event_date": "2023-07-20",
  "dimensions": {
    "linguistic_accuracy": 4.8,
    "domain_knowledge": 4.5,
    "presence": 4.9,
    "communication": 4.7,
    "punctuality": 5.0,
    "teamwork": 4.6,
    "overall": 4.7
  },
  "notes": "금융 용어에 매우 능숙하며 프로페셔널한 태도로 행사를 진행함",
  "incident_flags": {
    "late_arrival": false,
    "technical_issues": false,
    "client_complaints": false
  }
}

// 응답
{
  "success": true,
  "data": {
    "id": "ver-123",
    "project": "2023 금융 컨퍼런스",
    "verifier": "김현우",
    "event_date": "2023-07-20",
    "created_at": "2023-07-21T09:15:00Z"
  }
}
```

**전문가 검증 데이터 상세 조회**
- **GET** `/v1/experts/{expert_id}/verifications/{verification_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
  - `verification_id`: 검증 데이터 ID
- **응답**: 검증 데이터 상세 정보

**전문가 검증 데이터 업데이트**
- **PUT** `/v1/experts/{expert_id}/verifications/{verification_id}`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
  - `verification_id`: 검증 데이터 ID
- **요청 본문**: 업데이트할 검증 데이터
- **응답**: 업데이트된 검증 데이터

#### 1.4 전문가 가용성 및 요율 관리

**전문가 가용성 설정**
- **PUT** `/v1/experts/{expert_id}/availability`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 가용성 정보 배열
- **응답**: 업데이트된 가용성 정보

```json
// 요청 본문
{
  "availability_slots": [
    {
      "start_date": "2023-09-01",
      "end_date": "2023-10-31",
      "hours_per_week": 30,
      "time_to_start": "2 weeks"
    },
    {
      "start_date": "2023-11-15",
      "end_date": "2023-12-31",
      "hours_per_week": 20,
      "time_to_start": "immediate"
    }
  ]
}

// 응답
{
  "success": true,
  "data": {
    "availability_slots": [
      {
        "id": "avail-123",
        "start_date": "2023-09-01",
        "end_date": "2023-10-31",
        "hours_per_week": 30
      },
      {
        "id": "avail-124",
        "start_date": "2023-11-15",
        "end_date": "2023-12-31",
        "hours_per_week": 20
      }
    ]
  }
}
```

**전문가 요율 설정**
- **PUT** `/v1/experts/{expert_id}/rates`
- **URL 파라미터**:
  - `expert_id`: 전문가 ID
- **요청 본문**: 요율 정보 배열
- **응답**: 업데이트된 요율 정보

### 2. 프로젝트 및 요구사항 API

프로젝트와 관련된 API 엔드포인트

#### 2.1 프로젝트 CRUD 작업

**프로젝트 목록 조회**
- **GET** `/v1/projects`
- **쿼리 파라미터**: 
  - `page`: 페이지 번호
  - `limit`: 페이지당 항목 수
  - `status`: 프로젝트 상태로 필터링 (예: `draft,active,completed`)
- **응답**: 프로젝트 목록

**프로젝트 생성**
- **POST** `/v1/projects`
- **요청 본문**: 프로젝트 정보
- **응답**: 생성된 프로젝트 정보

```json
// 요청 본문
{
  "org_id": "org-123",
  "title": "2023 인공지능 컨퍼런스",
  "summary": "최신 AI 기술 동향과 적용 사례를 다루는 컨퍼런스",
  "problem_statement": "영어와 한국어 동시통역이 필요하며, AI 분야에 전문성이 있는 MC 필요",
  "deliverables": ["컨퍼런스 진행", "질의응답 세션 진행"],
  "engagement_type": "event",
  "start_target": "2023-10-15",
  "end_target": "2023-10-15",
  "budget_min": 500000,
  "budget_max": 800000,
  "currency": "KRW",
  "location_mode": "on-site",
  "timezone": "Asia/Seoul",
  "language": "ko",
  "confidentiality_level": "public"
}

// 응답
{
  "success": true,
  "data": {
    "id": "proj-789",
    "title": "2023 인공지능 컨퍼런스",
    "status": "draft",
    "created_at": "2023-08-14T11:45:00Z"
  }
}
```

**프로젝트 상세 조회**
- **GET** `/v1/projects/{project_id}`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **응답**: 프로젝트 상세 정보

**프로젝트 업데이트**
- **PUT** `/v1/projects/{project_id}`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **요청 본문**: 업데이트할 프로젝트 정보
- **응답**: 업데이트된 프로젝트 정보

**프로젝트 부분 업데이트**
- **PATCH** `/v1/projects/{project_id}`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **요청 본문**: 업데이트할 필드만 포함
- **응답**: 업데이트된 프로젝트 정보

**프로젝트 삭제**
- **DELETE** `/v1/projects/{project_id}`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **응답**: 성공 메시지

#### 2.2 프로젝트 역할 및 요구사항 관리

**프로젝트 역할 목록**
- **GET** `/v1/projects/{project_id}/roles`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **응답**: 프로젝트의 역할 목록

**프로젝트 역할 생성**
- **POST** `/v1/projects/{project_id}/roles`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
- **요청 본문**: 역할 정보
- **응답**: 생성된 역할 정보

```json
// 요청 본문
{
  "title": "한영 통역사",
  "headcount": 2,
  "seniority": "senior",
  "hiring_priority": "high"
}

// 응답
{
  "success": true,
  "data": {
    "id": "role-456",
    "title": "한영 통역사",
    "headcount": 2
  }
}
```

**프로젝트 역할 요구사항 설정**
- **PUT** `/v1/projects/{project_id}/roles/{role_id}/requirements`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
  - `role_id`: 역할 ID
- **요청 본문**: 요구사항 정보
- **응답**: 업데이트된 요구사항 정보

```json
// 요청 본문
{
  "free_text_requirements": "AI 분야에 전문성이 있고 한-영 동시통역 경험이 풍부한 통역사를 찾습니다.",
  "min_years_experience": 5,
  "rate_cap": 800000,
  "currency": "KRW",
  "travel_required": false,
  "work_hours_per_week": 8,
  "must_have_tags": ["tag-001", "tag-002"],
  "nice_to_have_tags": ["tag-003", "tag-004"],
  "language_requirements": {
    "primary": "ko",
    "target": ["en"],
    "min_proficiency": "professional"
  },
  "strictness": 7
}

// 응답
{
  "success": true,
  "data": {
    "id": "req-789",
    "must_have_tags": [
      {
        "id": "tag-001",
        "name": "AI 분야 지식"
      },
      {
        "id": "tag-002",
        "name": "한-영 동시통역"
      }
    ],
    "nice_to_have_tags": [
      {
        "id": "tag-003",
        "name": "컨퍼런스 경험"
      },
      {
        "id": "tag-004",
        "name": "IT 분야 경험"
      }
    ]
  }
}
```

### 3. 추천 API

추천 엔진의 기능에 접근하기 위한 API 엔드포인트

#### 3.1 추천 요청 및 결과

**추천 요청 생성**
- **POST** `/v1/recommendations/request`
- **요청 본문**: 추천 요청 정보
- **응답**: 추천 요청 ID 및 상태

```json
// 요청 본문
{
  "project_role_id": "role-456",
  "match_config_id": "config-123",  // 선택적, 없으면 기본값 사용
  "custom_weights": {  // 선택적, 기본 가중치 재정의
    "vector_similarity": 0.4,
    "quality": 0.3,
    "availability": 0.2,
    "rate_fit": 0.1
  }
}

// 응답
{
  "success": true,
  "data": {
    "matching_run_id": "run-123",
    "status": "processing",
    "estimated_completion_time": "2023-08-14T11:50:00Z"
  }
}
```

**추천 상태 조회**
- **GET** `/v1/recommendations/{matching_run_id}/status`
- **URL 파라미터**:
  - `matching_run_id`: 매칭 실행 ID
- **응답**: 추천 처리 상태

```json
{
  "success": true,
  "data": {
    "status": "completed",
    "progress": 100,
    "completed_at": "2023-08-14T11:49:30Z",
    "results_count": 15
  }
}
```

**추천 결과 조회**
- **GET** `/v1/recommendations/{matching_run_id}/results`
- **URL 파라미터**:
  - `matching_run_id`: 매칭 실행 ID
- **쿼리 파라미터**:
  - `page`: 페이지 번호
  - `limit`: 페이지당 항목 수
- **응답**: 추천된 전문가 목록

```json
{
  "success": true,
  "data": [
    {
      "rank": 1,
      "expert": {
        "id": "exp-123",
        "full_name": "김지원",
        "headline": "한영 전문 통역사",
        "languages": ["ko", "en"],
        "location": "서울",
        "rating_avg": 4.8,
        "verified_status": "verified"
      },
      "overall_score": 0.92,
      "scores": {
        "vector_similarity": 0.89,
        "taxonomy_overlap": 0.94,
        "quality": 0.95,
        "availability": 1.0,
        "rate_fit": 0.85
      },
      "highlights": [
        "AI 분야에서 5건의 검증된 프로젝트 경험",
        "한-영 동시통역 평균 평점 4.9",
        "프로젝트 일정에 100% 가용성"
      ],
      "risks": [
        "요율이 예산 상한에 근접함"
      ],
      "explanation": "김지원은 AI 분야에서 풍부한 경험을 가진 검증된 한-영 통역사입니다. 현장 검증 데이터에 따르면 특히 전문 용어 정확성과 청중과의 소통 능력이 뛰어납니다."
    },
    // 추가 추천 전문가들...
  ],
  "meta": {
    "matching_run": {
      "id": "run-123",
      "created_at": "2023-08-14T11:45:00Z",
      "completed_at": "2023-08-14T11:49:30Z",
      "method_version": "1.0.3"
    },
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 15
    }
  }
}
```

**추천 결과 상세 조회**
- **GET** `/v1/recommendations/{matching_run_id}/results/{expert_id}`
- **URL 파라미터**:
  - `matching_run_id`: 매칭 실행 ID
  - `expert_id`: 전문가 ID
- **응답**: 특정 전문가에 대한 상세 추천 결과

```json
{
  "success": true,
  "data": {
    "rank": 1,
    "expert": {
      "id": "exp-123",
      "full_name": "김지원",
      "headline": "한영 전문 통역사",
      "bio": "10년 경력의 국제 컨퍼런스 전문 통역사입니다...",
      // 전문가 상세 정보
    },
    "overall_score": 0.92,
    "scores": {
      "vector_similarity": 0.89,
      "taxonomy_overlap": 0.94,
      "quality": 0.95,
      "availability": 1.0,
      "rate_fit": 0.85
    },
    "skill_match": [
      {
        "skill": "AI 분야 지식",
        "required": true,
        "proficiency": 4,
        "verified": true,
        "match_score": 0.9
      },
      {
        "skill": "한-영 동시통역",
        "required": true,
        "proficiency": 5,
        "verified": true,
        "match_score": 1.0
      },
      // 기타 스킬 매치 정보
    ],
    "verification_evidence": [
      {
        "project": "2022 AI 서밋",
        "date": "2022-11-15",
        "role": "동시통역사",
        "domain": "인공지능",
        "key_strengths": ["전문용어 정확성", "집중력", "발음 명확성"],
        "verifier": "이대표"
      },
      // 기타 검증 증거
    ],
    "availability": {
      "match": "완전 가능",
      "conflicts": [],
      "details": "프로젝트 시작일로부터 2주 전부터 가능"
    },
    "rate": {
      "amount": 750000,
      "currency": "KRW",
      "type": "daily",
      "budget_fit": "예산 범위 내 (93.75%)"
    },
    "highlights": [
      "AI 분야에서 5건의 검증된 프로젝트 경험",
      "한-영 동시통역 평균 평점 4.9",
      "프로젝트 일정에 100% 가용성"
    ],
    "risks": [
      "요율이 예산 상한에 근접함"
    ],
    "explanation": "김지원은 AI 분야에서 풍부한 경험을 가진 검증된 한-영 통역사입니다. 현장 검증 데이터에 따르면 특히 전문 용어 정확성(4.9/5)과 청중과의 소통 능력(4.8/5)이 뛰어납니다. 지난 2년간 5건의 AI 관련 컨퍼런스에서 성공적으로 통역을 수행했으며, 특히 최근 '2022 AI 서밋'에서 이대표님에게 '정확한 전문용어 사용과 명확한 발음'으로 높은 평가를 받았습니다."
  }
}
```

#### 3.2 추천 파라미터 조정 및 재실행

**추천 파라미터 조정**
- **POST** `/v1/recommendations/{matching_run_id}/adjust`
- **URL 파라미터**:
  - `matching_run_id`: 매칭 실행 ID
- **요청 본문**: 조정할 파라미터
- **응답**: 새 매칭 실행 ID

```json
// 요청 본문
{
  "custom_weights": {
    "vector_similarity": 0.3,
    "quality": 0.4,
    "availability": 0.2,
    "rate_fit": 0.1
  },
  "filters": {
    "min_quality_score": 0.8,
    "verified_only": true
  }
}

// 응답
{
  "success": true,
  "data": {
    "original_matching_run_id": "run-123",
    "new_matching_run_id": "run-124",
    "status": "processing",
    "estimated_completion_time": "2023-08-14T12:05:00Z"
  }
}
```

#### 3.3 후보자 관리 및 피드백

**후보자 상태 업데이트**
- **PUT** `/v1/projects/{project_id}/roles/{role_id}/candidates/{expert_id}/status`
- **URL 파라미터**:
  - `project_id`: 프로젝트 ID
  - `role_id`: 역할 ID
  - `expert_id`: 전문가 ID
- **요청 본문**: 상태 정보
- **응답**: 업데이트된 상태

```json
// 요청 본문
{
  "status": "shortlisted",
  "reason": "팀 내부 검토 후 최종 후보로 선정",
  "notes": "비용 협상 필요"
}

// 응답
{
  "success": true,
  "data": {
    "expert_id": "exp-123",
    "status": "shortlisted",
    "updated_at": "2023-08-14T14:20:00Z"
  }
}
```

**추천 피드백 제공**
- **POST** `/v1/recommendations/{matching_run_id}/feedback`
- **URL 파라미터**:
  - `matching_run_id`: 매칭 실행 ID
- **요청 본문**: 피드백 정보
- **응답**: 피드백 저장 확인

```json
// 요청 본문
{
  "overall_satisfaction": 4,
  "relevance": 5,
  "diversity": 4,
  "usefulness": 4,
  "comments": "AI 분야 전문가 추천이 매우 정확했으나, 다양한 경력 수준의 후보가 있었으면 더 좋았을 것 같습니다."
}

// 응답
{
  "success": true,
  "data": {
    "feedback_id": "fb-123",
    "received_at": "2023-08-14T15:30:00Z"
  }
}
```

### 4. 보고서 API

추천 보고서 생성 및 관리를 위한 API 엔드포인트

#### 4.1 보고서 생성 및 관리

**추천 보고서 생성 요청**
- **POST** `/v1/reports/generate`
- **요청 본문**: 보고서 생성 정보
- **응답**: 보고서 생성 상태

```json
// 요청 본문
{
  "matching_run_id": "run-123",
  "expert_ids": ["exp-123", "exp-456", "exp-789"],
  "sections": [
    "project_summary",
    "methodology",
    "expert_profiles",
    "skill_analysis",
    "verification_evidence",
    "comparison",
    "recommendation"
  ],
  "branding": {
    "logo_url": "https://example.com/logo.png",
    "primary_color": "#00457C",
    "include_footer": true
  },
  "format": "pdf"
}

// 응답
{
  "success": true,
  "data": {
    "report_id": "rep-123",
    "status": "generating",
    "estimated_completion_time": "2023-08-14T15:40:00Z"
  }
}
```

**보고서 상태 조회**
- **GET** `/v1/reports/{report_id}/status`
- **URL 파라미터**:
  - `report_id`: 보고서 ID
- **응답**: 보고서 생성 상태

```json
{
  "success": true,
  "data": {
    "status": "completed",
    "completed_at": "2023-08-14T15:38:30Z",
    "file_size": 1458623,
    "format": "pdf"
  }
}
```

**보고서 다운로드**
- **GET** `/v1/reports/{report_id}/download`
- **URL 파라미터**:
  - `report_id`: 보고서 ID
- **응답**: 보고서 파일 (PDF/DOCX 등)

**보고서 공유 링크 생성**
- **POST** `/v1/reports/{report_id}/share`
- **URL 파라미터**:
  - `report_id`: 보고서 ID
- **요청 본문**: 공유 설정
- **응답**: 공유 링크 정보

```json
// 요청 본문
{
  "access_type": "link",
  "expiry_date": "2023-09-14T00:00:00Z",
  "password_protected": false
}

// 응답
{
  "success": true,
  "data": {
    "share_id": "share-123",
    "access_url": "https://api.communilab.ai/share/123abc",
    "expiry_date": "2023-09-14T00:00:00Z"
  }
}
```

### 5. 태그 및 분류 API

태그, 스킬, 산업 등의 분류체계를 관리하는 API 엔드포인트

**태그 목록 조회**
- **GET** `/v1/tags`
- **쿼리 파라미터**:
  - `type`: 태그 유형 (예: `skill`, `industry`, `tool`, `method`, `language`)
  - `q`: 검색어
- **응답**: 태그 목록

```json
{
  "success": true,
  "data": [
    {
      "id": "tag-001",
      "name": "동시통역",
      "type": "skill",
      "group_id": "group-skills",
      "group_name": "통역 기술"
    },
    {
      "id": "tag-002",
      "name": "AI",
      "type": "industry",
      "group_id": "group-tech",
      "group_name": "기술 산업"
    },
    // 추가 태그들...
  ],
  "meta": {
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 156
    }
  }
}
```

**태그 그룹 목록 조회**
- **GET** `/v1/tag-groups`
- **응답**: 태그 그룹 목록

**태그 생성**
- **POST** `/v1/tags`
- **요청 본문**: 태그 정보
- **응답**: 생성된 태그 정보

## API 구현 기술 스택

### 백엔드 기술
- **언어 및 프레임워크**: Python with FastAPI
- **데이터베이스**: PostgreSQL with pgvector extension
- **캐싱**: Redis
- **태스크 큐**: Celery (비동기 추천 처리)
- **문서화**: OpenAPI (Swagger)

### 보안 및 인증
- **인증**: JWT 기반 토큰 (POC에서는 단순화 가능)
- **CORS**: 적절한 CORS 헤더 설정
- **요청 제한**: Redis 기반 속도 제한
- **데이터 검증**: Pydantic 모델을 통한 입력 검증

### API 확장성
- API Gateway를 통한 라우팅
- 비동기 처리를 통한 장시간 실행 작업 처리
- 마이크로서비스로 확장 가능한 설계

## API 개발 우선순위

### Phase 1 (MVP)
1. 전문가 관리 API (CRUD)
2. 프로젝트 및 요구사항 API
3. 기본 추천 API (요청 및 결과 조회)

### Phase 2 (고도화)
1. 추천 파라미터 조정 및 재실행
2. 후보자 관리 및 피드백
3. 기본 보고서 API

### Phase 3 (확장)
1. 고급 보고서 생성 및 공유
2. 통합 API (CRM 등)
3. 분석 및 지표 API

## 결론

이 API 설계는 CommuniLab AI 전문가 추천 시스템의 핵심 기능에 접근할 수 있는 RESTful 인터페이스를 제공합니다. POC 단계에서는 Phase 1에 집중하여 기본적인 전문가 관리, 프로젝트 요구사항 정의, 그리고 핵심 추천 기능을 구현하고, 이후 단계적으로 기능을 확장해 나갈 수 있습니다. 이 설계는 확장성과 유지보수성을 고려하여 작성되었으며, 추후 요구사항 변화에 맞게 유연하게 수정될 수 있습니다.