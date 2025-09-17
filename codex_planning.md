# 통역가 추천 시스템 Codex 계획서

본 문서는 통역가 이력서·평가 데이터를 임베딩하고, 입력된 통역 프로젝트 정보에 가장 적합한 2명의 후보를 추천하는 시스템의 전체 설계/프로세스/태스크를 정의합니다.

참고 데이터
- 통합 CSV: `Dev/interpreter_resume_evaluation/translator_6_resume_eval_merged.csv`
- 분석 문서: `Dev/interpreter_resume_evaluation/interpreter_recommendation_system_analysis.md`
- 평가/프로필 원본 CSV: 동일 디렉토리(`evaluation_*`, `Interpreter_*`)에 위치

## 1) 핵심 고려사항
- 범위/요구: 언어쌍, 통역 형태(동시/순차/위스퍼), 온·오프라인, 산업/도메인(18개 카테고리), 일정/가용성, 보안요건.
- 데이터 원천: 통합 CSV + 평가 원본 + 상세 이력서(향후 확장) 일관 처리.
- 분류 체계: 18개 업계 라벨 고정 및 태그 표준화(동의어·오탈자 사전).
- 정확도 vs 설명가능성: 추천 근거(유사 프로젝트, 평점/최근성, 도메인 적합도) 생성.
- 개인정보/보안: PII 최소화, 접근제어, 저장/전송 암호화, 감사로그, 보존정책.
- 비용/성능: 임베딩 비용 관리, 캐싱, 배치 업데이트, 응답시간 ≤ 3s.

## 2) 데이터 처리(정제/정규화)
- 클린업/정규화
  - 인코딩 UTF-8 통일, 내부 개행→구분자(" | "), `n/a`→null, 날짜 `YYYY-MM-DD` 표준화.
  - 키 정합: `Talent_ID` 기준 유일화, `name` vs `Name` 불일치 시 `Talent_ID` 우선.
- 스키마 분리(정규화 산출물)
  - `interpreters.csv`: `Talent_ID, Name, School_std, Graduation_Year, Has_Lecture_Exp, Has_Certificate, Specialization_Tags_std, pjt_* 18개, primary_domains, years_experience`.
  - `evaluations.csv`: `Talent_ID, Source(client|comlab), Feedback_Text, Rating(상3/중2/하1), Evaluation_Date`.
  - `resumes.csv`: `Talent_ID, education_raw, work_experience_raw, certifications_raw, other_details_raw`.
- 표준화 사전
  - `School`/`Specialization_Tags` 표준 사전(동의어, 오탈자, 영문/한글 변형) 구축.
  - 18개 업계 라벨과 키워드 사전: `pjt_*`·`Specialization_Tags`·`industry_col_token` 교차 검증/보정.
- 피처 생성
  - 경력: `years_experience`(work_period 시작년도 파싱), `last_eval_days`(최근 평가 경과일).
  - 성과: `performance_score` = 평점(상3/중2/하1) × 소스가중치(client 1.0, comlab 0.8) × 최신성가중(≤2y 1.0, ≤5y 0.7, ≤10y 0.4, >10y 0.1)의 가중 평균.
  - 도메인: 18개 업계 원-핫/카운트 벡터, 상위 2~3개를 `primary_domains`로 산출.
  - 모달리티/언어쌍/자격: 이력서 키워드 추출(Boolean/카테고리화).
- 임베딩 입력 텍스트 생성
  - "프로필 요약 + 최근/대표 프로젝트(도메인별 1~3건) + 성과요약(평균/최근) + 특화스킬"을 하나의 문자열로 합성.
  - 평가 원문은 길 경우 대표/최근만 샘플링하여 포함.

## 3) 임베딩/인덱싱
- 모델 선택: 한국어 강점 임베딩 모델(or OpenAI) 검토. Chunk 크기 512~1k 토큰.
- 인덱스 설계
  - 프로필 임베딩 컬렉션: 통역사 1명당 1~N 문서. 메타데이터: `Talent_ID, domains, performance_score, modality, language_pair`.
  - (선택) 평가/프로젝트 컨텍스트 별도 컬렉션: 세밀 유사도 검색 강화.
- 벡터DB: FAISS(내장) 또는 Weaviate/Pinecone. 메타 필터 지원 필수.
- 업데이트 정책: 원본 변경/신규 평가 도착 시 증분 임베딩, 야간 배치로 전체 재생성.

## 4) 질의 처리/추천 파이프라인
- 입력 스키마(예)
  - `project_description, industry, language_pair, modality(simultaneous|consecutive|whisper), event_type, location_mode(onsite|remote), date_range, duration, audience_size, security_clearance, materials_provided`.
- 전처리
  - 구조 필드 추출/검증(산업/모달리티/언어쌍), `project_description` 임베딩 생성.
- 1차 검색
  - 벡터 검색: `project_description` → 프로필 임베딩 Top-K(예: 30).
  - 메타 필터: 언어쌍/모달리티/보안/지역 조건.
- 스코어링(가중 합산 예시)
  - 도메인 적합도 40%: 18개 도메인 매칭/코사인 유사도.
  - 유사 프로젝트 20%: 컨텍스트 유사도(보유 시).
  - 성과/최근성 20%: `performance_score` 정규화 점수.
  - 모달리티/이벤트형태 10%: 키워드 매칭.
  - 자격/학력/강의경험 10%: 규칙 기반 가산.
- 리랭킹/타이브레이크
  - 동점 시 최근 대형 프로젝트, 클라이언트 평점 우선.
- 반환
  - 최종 Top-2 후보 + 추천 근거(일치 도메인, 유사 프로젝트 예시, 평균/최근 평점, 핵심 스킬, 대표 피드백).

## 5) 시스템 구성 요소
- ETL/정제 서비스: CSV→정규화 파일/DB 적재, 표준화·피처 생성.
- 임베딩 서비스: 텍스트 합성/임베딩/인덱싱(배치·증분).
- 검색/랭킹 API: 후보 검색→필터→스코어링→리랭킹→Top-2 반환.
- Admin UI: 도메인 태깅 검수, 표준사전 관리, 로그/피드백 관리.
- 저장소
  - 데이터: S3/DB(PostgreSQL) + 버전 스냅샷.
  - 벡터: FAISS/Weaviate/Pinecone.
- 관측/로그: 추천요청, 후보/스코어, 선택/반려 피드백 로깅.

## 6) 운영/보안
- 인증/권한: Admin/PM 전용 접근, 프로젝트 데이터 접근 제어.
- 암호화: 저장·전송 암호화, 비밀/키 관리(AWS Secrets Manager 등).
- 프라이버시: 최소 수집, 비식별화, 보존/파기 정책.
- 모니터링: 정확도/지연/비용 대시보드, 경보.

## 7) 평가/개선
- 오프라인: 과거 프로젝트→정답 후보 라벨셋 구축, nDCG@2/Recall@2/Precision@2/MRR 계산.
- 온라인: 사용자 선택률, 반려사유 수집→가중치/룰/사전 업데이트.
- A/B 테스트: 스코어 가중치/모델 교체 실험.

## 8) 비용/성능 최적화
- 캐싱: 동일/유사 입력 캐시, 임베딩 결과 캐시.
- 배치 윈도우: 야간 재임베딩, 증분 처리 우선.
- 단계적 정밀도: 근사 KNN → 정밀 리랭킹.
- 토큰 절약: 텍스트 요약/압축, 대표 프로젝트 샘플링.

## 9) 프로세스 흐름(데이터→추천)
1. 데이터 수집/정제 → 2. 표준화/정규화 → 3. 피처·임베딩 텍스트 생성 → 4. 임베딩/인덱싱 → 5. 질의 전처리 → 6. 검색/필터 → 7. 스코어링/리랭킹 → 8. Top‑2 + 근거 반환 → 9. 피드백 수집/학습.

## 10) 전체 태스크(실행 목록)
- 데이터/표준화
  - 18개 업계 라벨·동의어 사전 정의 및 코드화.
  - `School`/`Specialization_Tags` 표준화 사전 작성.
  - 정규화 스크립트: interpreters/evaluations/resumes 분리 생성.
- 피처/임베딩
  - `performance_score` 계산 모듈(가중치 파라미터화).
  - 도메인 벡터/`primary_domains` 산출 모듈.
  - 임베딩 텍스트 생성기(최근/대표 프로젝트 샘플링 포함).
  - 임베딩/인덱싱 파이프라인(배치+증분).
- 검색/랭킹
  - 프로젝트 입력 파서(스키마 검증/키 추출).
  - 벡터 검색 + 메타 필터 모듈.
  - 스코어링/리랭킹 엔진(가중치 설정/실험 가능).
  - 추천 근거 생성기(설명 템플릿).
- 서비스/운영
  - API 설계/구현(`POST /recommendations`).
  - Admin UI(도메인 태깅 검수, 사전 편집, 로그 열람).
  - 로깅/모니터링/대시보드.
  - 권한/비밀/암호화 구성.
- 평가/개선
  - 오프라인 벤치마크 세트 구축 및 지표 계산 파이프라인.
  - 온라인 피드백 루프(선택/반려/사유 수집→모델/가중치 갱신).
- 배포/인프라
  - 환경 분리(dev/stage/prod), CI/CD.
  - 스케줄러(배치 재임베딩), 장애 복구/롤백.

## 11) 단계별 로드맵
- Phase 0(1주)
  - 사전/표준화 정의, 스키마 정리, MVP 스펙 동결.
- Phase 1(2주)
  - 정제·정규화 스크립트, 임베딩 텍스트/인덱스, 기본 검색/스코어링, Top‑2 API.
- Phase 2(2~3주)
  - 컨텍스트 임베딩 추가, 리랭킹/설명 강화, Admin UI, 오프라인 지표.
- Phase 3(지속)
  - 온라인 피드백 루프, 비용/성능 최적화, 모델/가중치 튜닝.

## 12) 18개 업계 도메인 표준 라벨(참조)
- IT/기술/통신
- 노동/노무/인사/HR
- 법률/규제/행정
- 조선/해양/물류
- 금융/경제/보험/회계/세무
- IPO/IR/투자자관계/증권상장
- 에너지/자원/환경/기후
- 반도체/디스플레이/전자
- 블록체인/가상자산/핀테크
- 의료/제약/보건/바이오
- 식품/농업/F&B
- 소비재/유통/리테일/마케팅
- 건설/건축/인프라
- 국방/안보/방위산업/무기
- 자동차/모빌리티/항공우주
- 외교/정치/국제관계/북한
- 배터리/전기화학/소재
- 문화/엔터/미디어/스포츠

## 13) 초기 구현 산출물 제안(파일 구조 예시)
- `Dev/interpreter_resume_evaluation/process_translators.py`: 정제·정규화·피처·임베딩 텍스트 생성.
- `Dev/interpreter_resume_evaluation/build_index.py`: 임베딩/벡터 인덱스 생성(FAISS 등).
- `Dev/interpreter_resume_evaluation/recommend.py`: 추천 파이프라인(입력→Top‑2+근거 반환) 데모.
- `Dev/interpreter_resume_evaluation/config.yaml`: 가중치/사전/경로 설정.
- `Dev/interpreter_resume_evaluation/dictionaries/`: 표준화 사전(학교, 태그, 업계 동의어).

원하시면 위 산출물 골격 생성을 바로 진행하겠습니다.

