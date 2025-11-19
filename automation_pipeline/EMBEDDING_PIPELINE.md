# Embedding Update Automation – Technical & Usage Guide

이 문서는 통역가 추천 보고서 서비스의 임베딩 업데이트 자동화 파이프라인을 **사용 설명서 + 기술 설명서** 형태로 정리한 것이다. 각 섹션은 목적(Reasoning)과 구현(Action)을 짝지어 설명하고, 작성 후 검토(Meta Review) 단계까지 포함해 누락된 내용이 없는지 확인한다.

## 0. Automation Status Snapshot (2025-02-15)

| 단계 | 스크립트/도구 | 주요 기능 | 자동화 상태 |
|------|---------------|-----------|--------------|
| Step 1 | `automation_pipeline/step1_word_to_pdf.py` | Word(.doc/.docx) → PDF 변환, 페이지 카운트 추출 | 수동 실행(필요 시 `run_pipeline.py --run-word-stage --word-dir <dir>`) |
| Step 2 | `automation_pipeline/step2_resume_csv.py` | PDF → 이미지 → Bedrock Claude → 구조화 CSV (`resume_data.csv`) | `run_pipeline.py` 기본 경로 포함 |
| Step 3 | `automation_pipeline/step3_profile_eval_merge.py` | 평가 테이블 정규화, 프로필 병합, 기존 데이터와 concat → `translator_19_resume_eval_merged.csv` | `run_pipeline.py` 기본 경로 포함 |
| Step 4 | `automation_pipeline/step4_chunk_and_embed.py`, `change_detector.py` | 산업별 청킹, 특수성 플래그, 해시 기반 변경 감지, FAISS/manifest/meta 생성 | `run_pipeline.py` 내 Step4 → 해시 비교 → 증분 업데이트 자동 수행 |
| Incremental Worker | `automation_pipeline/incremental_update.py` | Pending talent만 재임베딩, LangChain FAISS 삭제/삽입, manifest 갱신 | Step4에서 pending 기록 후 자동 호출 (필요 시 독립 실행) |
| Watcher | `automation_pipeline/watch_and_update.py` | `resume/`, `word_docs/`, `structured/` 감시 → Step2~4 자동 재실행 | 백그라운드 서비스로 기동 시 상시 자동화 |
| 문서 | `PIPELINE_OVERVIEW.md`, `vector_update.md`, `AUTOMATION_STATUS.md`, 본 문서 | 전체 플로우, 증분 업데이트 PRD, 구현 현황 요약 | 2025-02-15 기준 최신화 완료 |

**Meta Review:** 상태 표에 각 스크립트/목적/자동화 여부가 담겼는지 확인 ✅

## 1. Service Overview

| Reasoning | Action |
|-----------|--------|
| 통역사 이력서와 평가 데이터를 표준화·임베딩하여 추천 서비스 품질을 유지해야 한다. | `automation_pipeline/run_pipeline.py`가 Word/PDF 변환 → Bedrock 추출 → 평가·이력서 병합 → 산업별 조각 생성 및 임베딩 → S3 배포 → SSM 동기화 순으로 실행한다. |
| 동일한 이력서가 다시 들어왔을 경우 불필요한 재임베딩을 피해야 한다. | `change_detector.py`가 CSV 조각 해시를 비교해 변경된 인재만 큐에 넣고, `incremental_update.py`가 해당 인재의 벡터만 재계산한다. |
| 파이프라인이 어떤 기술로 구성되어 있는지 궁금해 한다. | LibreOffice(Word→PDF), PyMuPDF+Pillow(이미지 추출), AWS Bedrock(Claude 기반 LLM), Pandas/NumPy(병합·집계), LangChain+Ollama(임베딩), FAISS(벡터 저장소), boto3(S3/SSM) 등 외부 컴포넌트를 조합한다. |

**핵심 산출물**

- 구조화 CSV (`resume_data.csv`, `profile_eval_merged_4add.csv`, `translator_19_resume_eval_merged.csv`)
- 산업 조각 및 메타 (`interpreter_chunks.csv`, `interpreters.csv`, `interpreters.json`, `industry_project_medians.json`)
- 벡터 인덱스 (`faiss_ollama_index/index.faiss` 및 메타)
- 스냅샷 업로드 (`s3://communilab-artifacts-2025/snapshots/prod/...`)

**Meta Review:** 개요에 데이터 흐름, 사용 기술, 차별화 포인트(변경 감지, 산출물)를 모두 언급했는지 확인 ✅

### Quick Start for Operators

| Reasoning | Action |
|-----------|--------|
| 운영자가 “무엇을 설치하고, 어떤 순서로 실행해야 하는지”를 빠르게 파악할 수 있어야 한다. | 최소 전제 조건과 대표 실행 명령을 한 곳에 모아둔다. |

- **전제 조건**
  - Python 3.10+ 또는 Docker 24+, Git, AWS CLI v2 (옵션).
  - AWS IAM Role 또는 자격 증명으로 Bedrock, S3, SSM에 접근 가능해야 한다.
  - 로컬/EC2에 LibreOffice 설치 또는 `libreoffice_local/` 디렉터리 준비(Word→PDF 사용 시).
- **로컬 venv 실행 흐름**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  # Bedrock/Ollama/SSM/S3 설정을 env.list 또는 .env에 채운 뒤
  FLASK_SECRET_KEY=dev python app.py        # 대시보드 실행
  # 또는 파이프라인 직접 실행
  python automation_pipeline/run_pipeline.py --faiss-dir faiss_ollama_index
  ```
- **Docker 실행 흐름**
  ```bash
  docker build -t communilab-pipeline .
  docker run -d --name communilab-pipeline \
    --env-file env.list \
    -p 8001:8001 \
    -v $(pwd):/app \
    communilab-pipeline
  # http://<host>:8001 에서 대시보드 접속
  ```
- **필수 데이터 파일 요약**
  - `evaluation_Evaluation_Table_Details.csv`, `evaluation_Interpreter_Profile_Table_Data.csv` (평가/프로필)
  - 이력서 PDF (`resume/` 또는 `word_docs/` + Step1)
  - (있는 경우) 기존 결과 `translator_6_resume_eval_merged.csv`, 신규 이력서 CSV `resume_13_csv.csv`

**Meta Review:** 운영자가 이 섹션만 보고도 “어디서부터 시작할지” 알 수 있는지 확인 ✅

### Stage Overview – Tasks / Inputs / Outputs

| Stage | Scripts / Modules | 주요 태스크 | 주요 입력 | 주요 출력 |
|-------|-------------------|-------------|-----------|-----------|
| Stage 0 – 환경/입력 준비 | `app.py`, `Dockerfile`, `env.list` | venv/Docker 런타임 준비, 필수 디렉터리 생성(`resume/`, `pdf_docs/`, `resume_images/`, `.cache/`, `logs/`), 평가/프로필 CSV 배치 | 코드 리포지토리, `env.list`, `evaluation_*.csv`, 기존 `translator_6_resume_eval_merged.csv`/`resume_13_csv.csv` (있으면) | 정해진 디렉터리 구조, 파이프라인 실행 전제(환경 변수, 기본 CSV) |
| Stage 1 – Word → PDF | `step1_word_to_pdf.py`, LibreOffice | Word(`.doc/.docx`)를 PDF로 변환, 페이지 수 집계 | `word_docs/*.docx` (또는 `--word-dir`) | `pdf_docs/*.pdf`, 선택적 페이지 카운트 JSON |
| Stage 2 – Resume PDF → CSV | `step2_resume_csv.py`, Bedrock Claude | PDF를 이미지로 분해, Claude Sonnet 4.5로 JSON 추출, 18개 `pjt_*` + 메타데이터를 `resume_data.csv`로 구조화 | `resume/*.pdf` (또는 `--resume-dir`), Bedrock 관련 env (`INFERENCE_PROFILE_ARN` 등) | `resume_images/*.jpg`, `resume_images/debug_response_*.txt`, `resume_data.csv` |
| Stage 3 – 평가/프로필/이력서 병합 | `step3_profile_eval_merge.py` | 평가 상세/프로필 테이블을 정규화해 `profile_eval_merged_4add.csv` 생성, 신규/기존 이력서 CSV를 concat해 `translator_19_resume_eval_merged.csv` 작성 | `evaluation_Evaluation_Table_Details.csv`, `evaluation_Interpreter_Profile_Table_Data.csv`, `resume_13_csv.csv`, `translator_6_resume_eval_merged.csv` | `profile_eval_merged_4add.csv`, `translator_19_resume_eval_merged.csv` |
| Stage 4 – 청킹 + 메타 | `step4_chunk_and_embed.py` (청킹 부분) | `translator_19...`를 산업별 프로젝트 청크(`interpreter_chunks.csv`)와 통역사 메타(`interpreters.csv`)로 분해, `industry_project_medians.json`, `interpreters.json` 생성, specialty 플래그 계산 | `translator_19_resume_eval_merged.csv` | `interpreter_chunks.csv`, `interpreters.csv`, `industry_project_medians.json`, `interpreters.json` |
| Stage 5 – Ollama 임베딩 + FAISS | `step4_chunk_and_embed.py` (임베딩 부분), FAISS, Ollama | `interpreter_chunks.csv`를 LangChain `Document`로 변환, Ollama(bge-m3)로 임베딩 생성, FAISS 인덱스/manifest 저장 | `interpreter_chunks.csv`, `OLLAMA_HOST`, `OLLAMA_MODEL` | `faiss_ollama_index/index.faiss`, `faiss_ollama_index/index.pkl`, `faiss_ollama_index/manifest.json` |
| Stage 6 – 변경 감지 + 증분 업데이트 | `change_detector.py`, `incremental_update.py` | 새 chunk CSV와 `.cache/chunk_hashes.json` 비교, 변경된 `talent_id`를 `.cache/pending_updates.json`에 누적, 기존 FAISS에서 해당 chunk/doc만 삭제/재삽입 후 manifest 갱신 | `interpreter_chunks.csv`, `.cache/chunk_hashes.json`, `.cache/pending_updates.json`, 기존 `faiss_ollama_index/` | 업데이트된 `faiss_ollama_index/` (증분 변경 반영), 새 해시/펜딩 큐 |
| Stage 7 – 스냅샷 + 원격 동기화 | `run_pipeline.upload_artifacts_to_s3`, `ssm_sync.py`, `scripts/sync_main_server_from_s3.sh` | CSV/벡터/메타를 S3 스냅샷으로 업로드, `SSM_SYNC_COMMAND` 템플릿 렌더링, SSM RunCommand로 `/opt/communi/bin/sync_from_s3.sh <timestamp>` 실행, 프로덕션 서버 데이터/인덱스 동기화 및 서비스 재시작 | Stage 3~6 결과물, `ARTIFACT_S3_BUCKET`, `ARTIFACT_S3_PREFIX`, `SSM_SYNC_*` env, 원격 sync 스크립트 | S3 스냅샷 파일, 최신 CSV/벡터를 반영한 프로덕션 추천 서비스 상태 |

**Meta Review:** 각 Stage별로 “무엇을, 무엇으로부터, 무엇을 만들어내는지”가 한 눈에 보이는지 확인 ✅

## 2. Core Artifacts & Directories

| Artifact / Directory | 설명 |
|----------------------|------|
| `pdf_docs/*.pdf` | Step1에서 LibreOffice로 변환한 PDF. |
| `resume_images/*.jpg` 및 `resume_images/debug_response_*.txt` | Step2가 Bedrock에 보낼 페이지 이미지/디버그 로그. |
| `resume_data.csv` | Claude 추출 결과를 구조화한 이력서 메타데이터(`pjt_*`, `industry_col_token`, `source_file` 등 포함). |
| `profile_eval_merged_4add.csv`, `translator_19_resume_eval_merged.csv` | 평가/프로필/기존 CSV 병합 결과 (Step3 출력). |
| `interpreter_chunks.csv`, `interpreters.csv` | 산업별 청크 및 통역사 메타 + 특수 플래그 (Step4 출력). |
| `evaluation_Evaluation_Table_Details.csv`, `evaluation_Interpreter_Profile_Table_Data.csv` | Step3 입력 CSV (기본 `automation_pipeline/` 루트). |
| `translator_6_resume_eval_merged.csv`, `resume_13_csv.csv` | 기존/신규 이력서 데이터. concat 후 `translator_19...` 생성. |
| `faiss_ollama_index/` (`index.faiss`, `index.pkl`, `manifest.json`) | Ollama(bge-m3) 임베딩으로 작성된 벡터 스토어. |
| `word_docs/`, `pdf_docs/`, `resume/`, `uploads/` | 원본 문서, 변환 결과, 임시 업로드 저장 위치. Step2 인자에 따라 PDF↔Word 디렉터리를 교차 사용. |

**Meta Review:** 주요 산출물과 디렉터리를 목록화했는지 확인 ✅

## 3. Architecture & Data Flow

| Reasoning | Action |
|-----------|--------|
| 파이프라인이 어떤 구성 요소로 통신하는지 알아야 운영·배포가 수월하다. | 아래 다이어그램과 항목으로 컴포넌트 관계를 정의한다. |

```
Watchers ──► run_pipeline.py ──► {step1..step4} ──► change_detector / incremental_update
    │                                │                               │
    │                                └─► artifacts (CSV/FAISS)       └─► .cache state
    └─► env.list                     │
                                     └─► upload_artifacts_to_s3 ──► S3 snapshots ──► SSM RunCommand ──► sync_from_s3.sh ──► prod backend
```

1. **Ingestion Surface**
   - `resume/`, `word_docs/` 등 로컬 디렉터리. `step1_word_to_pdf.py`는 LibreOffice를 사용하여 PDF로 통일한다.
   - `watch_and_update.py`는 `watchdog`으로 디렉터리를 감시하며 변경 시 파이프라인을 재실행한다.
2. **Processing Core**
   - `run_pipeline.py`가 각 `{StepN}` 스크립트를 순차 실행하고, 옵션/환경변수를 단일 CLI에서 관리한다.
   - Bedrock, Ollama, Pandas, LangChain, FAISS, boto3 등의 외부 의존성을 호출한다.
3. **Change Detection & Incremental Embedding**
   - `change_detector.py`가 최신 조각 CSV와 `.cache/chunk_hashes.json`을 비교해 변경 인재 ID를 산출한다.
   - `incremental_update.py`가 `.cache/pending_updates.json`에 적재된 대상만 임베딩하여 벡터스토어를 부분 갱신한다.
4. **Artifact Packaging**
   - `upload_artifacts_to_s3()` (`run_pipeline.py:214-274`)가 `structured/`, `filtering/`, `vector_index/` 카테고리로 묶어 스냅샷을 업로드한다.
   - 각 업로드는 ISO8601 UTC 타임스탬프(`20241007T091200Z`) 기준으로 버저닝된다.
5. **Remote Sync & Serve**
   - `ssm_sync.py`/`trigger_ssm_sync()`가 AWS SSM RunCommand를 발행하고, 프로덕션 호스트에서 `/opt/communi/bin/sync_from_s3.sh <timestamp>`를 실행시킨다.
   - 동기화 스크립트는 `aws s3 sync`로 데이터/벡터 디렉터리를 갱신한 뒤 Docker 또는 systemd 서비스를 재기동한다.
6. **Web Dashboard (`app.py`, `templates/dashboard.html`)**
   - Flask 기반 UI로 이력서/평가 CSV 업로드, S3 미러링, 파이프라인 수동 실행, 로그 다운로드를 제공한다.
   - `/upload/resume`는 파일을 `resume/`에 저장하고 `rename_resumes.py`를 호출한 뒤 파이프라인을 트리거하며, S3 자격이 있으면 `UPLOAD_S3_BUCKET`/`PREFIX`로 복제한다.
   - `/upload/evaluation`은 평가 CSV를 덮어쓴 후 파이프라인을 기동한다. `/talents/add`로 수동 인재 등록, `/pipeline/run`으로 강제 실행, `/logs`로 최근 로그 다운로드가 가능하다.
   - 대시보드는 `.cache/pipeline_status.json`과 `.cache/upload_events.json`을 사용해 최근 실행 상태와 이벤트를 기록하고, `dashboard_stats` 카드로 출력 개수/오류 횟수를 시각화한다.

**Meta Review:** 핵심 컴포넌트, 기술 스택, 데이터 흐름(입력→처리→감지→배포→동기화)이 모두 설명되었는지 점검 ✅

## 4. Web Dashboard Runtime & Deployment

| Reasoning | Action |
|-----------|--------|
| 대시보드를 통해 업로드/상태 모니터링/파이프라인 제어를 수행하므로, 백엔드·프런트엔드·컨테이너 구성과 필수 환경을 문서화해야 한다. | 아래 구성요소를 참고하여 배포/운영 시 동일한 환경을 재현한다. |

- **Backend (`app.py`)**
  - 단일 Flask 애플리케이션이 모든 API를 제공한다. 초기화 시 `resume/`, `pdf_docs/`, `uploads/`, `logs/`, `.cache/` 등 필수 디렉터리를 생성하고(`ensure_dirs()`), `/pipeline/run` 호출 시 백그라운드 스레드에서 `automation_pipeline/run_pipeline.py`를 실행한다.
  - `PIPELINE_CMD`와 `RENAME_CMD`는 Word→PDF 변환, rename 매핑, 파이프라인 옵션을 고정해 사용한다.
  - 상태/이벤트는 `.cache/pipeline_status.json`, `.cache/upload_events.json`에 저장되며, 최대 20개의 타임라인을 유지한다.
  - `/upload/resume`, `/upload/evaluation`, `/talents/add`, `/pipeline/run`, `/logs` 등의 엔드포인트가 파일 업로드, 수동 Talent 관리, 수동 트리거, 로그 다운로드를 담당한다.
  - `UPLOAD_S3_BUCKET`/`UPLOAD_S3_PREFIX`가 설정되면 업로드 파일을 동일 Key로 S3에 미러링한다.
- **Frontend (`templates/dashboard.html`)**
  - Bootstrap 5와 Bootstrap Icons CDN을 사용한 단일 HTML 템플릿으로 구성된다.
  - Resume/Evaluation 업로드 카드, Pipeline Status 카드(상태 뱃지 + 로그 토글), Outputs 다운로드 리스트, 이벤트 타임라인, Talent 관리 모달 UI로 나뉜다.
  - 자바스크립트로 5~15초 간격 상태 폴링을 수행해 뱃지/타임라인을 최신화한다.
- **Container Runtime**
  - `Dockerfile`은 Python 3.10-slim 이미지 위에 `PORT=8001`, `GUNICORN_WORKERS=4` 기본값으로 Gunicorn을 실행한다.
  - 추천 실행 명령:
    ```bash
    docker run -d --name communilab-pipeline \
      --env-file env.list \
      -p 8001:8001 \
      -v /home/ec2-user/environment/z_Test/Communilab_docu_embedding:/app \
      communilab-pipeline
    ```
  - 컨테이너는 호스트 경로를 `/app`으로 마운트하므로 Cloud9/EBS에 있는 동일한 파일을 실시간으로 사용한다.
- **Environment Variables (`env.list`)**
  - `OLLAMA_HOST`, `OLLAMA_MODEL`, `AWS_DEFAULT_REGION`, `BEDROCK_ENDPOINT_URL`, `INFERENCE_PROFILE_ARN` 등 임베딩/Bedrock 설정.
  - `FLASK_SECRET_KEY`는 기본 `communi-lab-secret`이지만, 프로덕션에서는 환경 변수로 재정의한다.
  - `UPLOAD_S3_BUCKET`, `UPLOAD_S3_PREFIX`를 지정하면 업로드 파일을 S3에도 저장한다.

**Meta Review:** 대시보드 백엔드/프런트엔드/컨테이너/환경 구성 요소가 모두 설명되었는지 확인 ✅

## 5. Stage-by-Stage Processing

| Stage | Reasoning | Action (Scripts / Key Flags) |
|-------|-----------|-------------------------------|
| Step 1 – Word ➜ PDF | 입력 형식 다양성을 줄여 OCR/LLM 안정성을 확보 | `step1_word_to_pdf.py --input-dir word_docs --output-dir pdf_docs --page-count-json pdf_counts.json` |
| Step 2 – Resume Parsing | Bedrock LLM으로 PDF에서 JSON 필드를 추출 | `step2_resume_csv.py --input-dir resume --word-dir resume --word-pdf-dir pdf_docs --csv-output resume_data.csv` |
| Step 3 – Evaluation Merge | 고객/커뮤니랩 평가, 기존 CSV, 신규 추출본을 하나로 통합 | `step3_profile_eval_merge.py --feedback-csv evaluation_Evaluation_Table_Details.csv --profile-csv evaluation_Interpreter_Profile_Table_Data.csv --resume-csv resume_13_csv.csv --existing-merged-csv translator_6_resume_eval_merged.csv --final-output-csv translator_19_resume_eval_merged.csv` |
| Step 4 – Chunk & Embed | 산업군별 프로젝트 문장을 조각내고 Ollama 임베딩 생성 | `step4_chunk_and_embed.py --source-csv translator_19_resume_eval_merged.csv --chunk-output interpreter_chunks.csv --interpreters-output interpreters.csv --faiss-dir faiss_ollama_index --ollama-host $OLLAMA_HOST --ollama-model $OLLAMA_MODEL` |

### Step 1 세부
- **코드 위치:** `automation_pipeline/step1_word_to_pdf.py:11-74`.
- **사용 기술:** `find_libreoffice_bin()`으로 `LIBREOFFICE_BIN` → `libreoffice_local/opt/**/soffice` → 시스템 PATH 순으로 LibreOffice 바이너리 검색, PyPDF2 페이지 카운트.
- **동작:** `convert_word_docs()`가 `.doc/.docx` 파일을 순회해 PDF로 변환하고, `collect_page_counts()`가 PDF 페이지 수를 측정하여 JSON에 기록한다.
- **FAQ 예시:** "왜 LibreOffice인가?" → 헤드리스 변환을 지원하고 대량 변환 시 안정적이기 때문이다. `run_pipeline.py --run-word-stage --word-dir <dir>`로 이 단계를 파이프라인 초기에 강제로 실행할 수 있다.

### Step 2 세부
- **코드 위치:** `automation_pipeline/step2_resume_csv.py` (전체 파일).
- **필수 환경 변수:** `.env` 또는 시스템 환경에 `AWS_ACCESS_KEY_ID/SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`, `BEDROCK_ENDPOINT_URL`, `INFERENCE_PROFILE_ARN`이 있어야 한다.
- **사용 기술:** PyMuPDF(`fitz`)로 PDF 페이지를 이미지로 추출, `boto3`로 Bedrock Claude 모델 호출, `transformers.AutoTokenizer('BAAI/bge-m3')`로 토큰 수 계산, Pandas로 CSV 구성.
- **프롬프트 구조:** `RESUME_EXTRACTION_PROMPT`에서 항목화된 JSON schema를 안내하고, 모델 응답을 `json.loads`로 검증한다.
- **산출물:** `resume_data.csv`, `resume_images/` 폴더, 추출 로그(`logs/step2_*`), `industry_col_token` 등 산업/전문성 파생 컬럼.

### Step 3 세부
- **코드 위치:** `automation_pipeline/step3_profile_eval_merge.py:1-145`.
- **사용 기술:** Pandas groupby/merge, 한글 로그 메시지.
- **동작:** `restructure_feedback_data()`가 고객사/커뮤니랩 피드백을 구분하고, `clean_duplicate_talents()`로 `Talent_ID` 중복을 제거한다. 이후 `resume_13_csv.csv`(신규 13건)와 `translator_6_resume_eval_merged.csv`(기존 6건)를 concat 하여 `translator_19_resume_eval_merged.csv`를 만든다.
- **FAQ 예시:** "기존 merged CSV는 왜 앞에 붙이나?" → 이전 배치 결과를 유지하면서 최신 데이터를 덧붙여 히스토리를 남기기 위해서다.

### Step 4 세부
- **코드 위치:** `automation_pipeline/step4_chunk_and_embed.py:1-250`.
- **사용 기술:** Pandas, LangChain `Document`, 사용자정의 `OllamaEmbeddings`(동일 파일 내 클래스), FAISS 인덱스, requests/Ollama HTTP API.
- **동작:** `build_project_chunks()`가 산업별 `pjt_*` 열을 순회해 `chunk_size` 단위로 문장을 묶고, `build_interpreters_meta()`가 메타 데이터를 생성한다. `collect_unique_clients()`는 chunk 텍스트에서 클라이언트 이름을 추출하여 검색 필터에 활용한다.
- **임베딩:** `OllamaEmbeddings.embed_documents()`가 Ollama REST API로 텍스트를 전송하고, `langchain_community.vectorstores.FAISS`가 벡터를 저장한다.
- **산출물:** `interpreter_chunks.csv`, `interpreters.csv`, `faiss_ollama_index/`(index/manifest/meta), `industry_project_medians.json`, `interpreters.json`.
- **변경 감지:** 조각 CSV 생성이 끝나면 `record_chunk_snapshot()`이 `.cache/chunk_hashes.json`을 갱신하고, `detect_changed_talents()`가 직전 값과 비교하여 `.cache/pending_updates.json`을 자동 관리한다.

**보조 단계**

- `step4_chunk_and_embed.py`는 `PJT_COLUMN_MAPPING` 필드를 순회하며 산업별 텍스트를 chunk size(기본 30) 단위로 합친다.
- 조각 ID는 `MD5(talent|industry|index|chunk)`로 생성되어 재실행 시에도 안정적이다.
- `industry_project_medians.json`, `interpreters.json` 등 집계 데이터를 함께 생성하여 추천 서비스 필터링에 활용한다.

**Meta Review:** 각 스테이지의 목적·주요 인자·출력 파일·사용 기술·FAQ를 모두 서술했는지 확인 ✅

### Interpreters JSON & FAISS Manifest Schema (How Backend Uses Them)

| Reasoning | Action |
|-----------|--------|
| 추천 서비스/백엔드가 어떤 필드들을 기대하는지 알 수 있어야, 임베딩 파이프라인 변경 시 호환성을 보장할 수 있다. | `interpreters.json`과 `faiss_ollama_index/manifest.json`의 대표 필드를 소개하고, 검색/추천 서비스가 이들을 어떻게 소비하는지 정리한다. |

- **`interpreters.json` (예시 구조)**
  ```json
  {
    "talentId": "TAL-001",
    "name": "김통역",
    "primarySpecializations": ["IT/기술/통신", "의료/제약/보건/바이오"],
    "industryTokenMap": {
      "IT/기술/통신": 42.0,
      "의료/제약/보건/바이오": 15.0
    },
    "industrySummary": [
      { "industry": "IT/기술/통신", "project_count": 30 },
      { "industry": "의료/제약/보건/바이오", "project_count": 10 }
    ],
    "flags": {
      "hasMedicalExpertise": true,
      "hasLegalExperience": false,
      "hasSemiconductorExperience": false,
      "hasDefenseExperience": false,
      "hasTopTierDiplomacy": false,
      "hasItInhouseExperience": true
    },
    "averageClientRating": 4.8,
    "averageComlabRating": 4.7,
    "clientFeedbackText": "고객사 피드백 텍스트...",
    "comlabFeedbackText": "커뮤니랩 피드백 텍스트...",
    "workExperienceYears": 7,
    "workExperience": "주요 경력 요약...",
    "certifications": "통역 관련 자격증...",
    "otherDetails": "기타 참고 정보...",
    "profileText": "산업별 프로젝트 텍스트들이 합쳐진 장문 프로필..."
  }
  ```
  - 추천/검색 서비스는 이 JSON을 로딩해 통역사별 메타데이터를 구성하고:
    - **필터링**: `primarySpecializations`, `industrySummary`, `flags`를 기반으로 산업/전문성 조건 필터링
    - **가중치/점수**: `industryTokenMap`, `project_count`를 이용해 특정 산업에서의 경험 강도를 스코어링
    - **설명/프롬프트 구성**: `profileText`, 피드백 텍스트, 경력/자격증 설명을 LLM 프롬프트나 UI 설명에 활용

- **`faiss_ollama_index/manifest.json` (예시 구조)**
  ```json
  {
    "model": "bge-m3",
    "host": "http://54.80.195.41:11434",
    "chunk_file": "interpreter_chunks.csv",
    "num_chunks": 1234,
    "created_at": "2025-02-15T09:12:34.567890Z",
    "last_incremental_run": "2025-02-15T10:01:23.456789Z",
    "last_incremental_talents": ["TAL-001", "TAL-023"],
    "last_incremental_summary": {
      "added_chunks": 40,
      "deleted_chunks": 40
    }
  }
  ```
  - 백엔드는 `manifest.json`을 사용해:
    - **호환성 체크**: 모델/호스트가 현재 검색 서버 설정과 일치하는지 확인
    - **헬스체크**: `num_chunks`를 `interpreter_chunks.csv` 행 수와 비교하거나, `last_incremental_run`을 기준으로 최신 상태인지 확인
    - **운영 로깅**: 어떤 `talentId`들이 최근 증분 업데이트 되었는지 기록/모니터링
  - 검색 서비스는 `faiss_ollama_index/`를 그대로 로드(`FAISS.load_local(...)` 패턴)해서 쿼리 벡터를 임베딩하고, 가장 가까운 chunk를 찾아 해당 `talent_id`를 추천/매칭 결과로 노출한다.

**Meta Review:** interpreters/manifest 산출물이 실제 백엔드/검색에서 어떻게 소비되는지, 필드 구조까지 명확히 설명했는지 확인 ✅

### (보충) run_pipeline.py 제어 흐름
- **핵심 코드:** `automation_pipeline/run_pipeline.py:118-356`.
- **옵션 파싱:** argparse로 모든 경로/버킷/SSM 옵션을 CLI 혹은 `env.list`에서 받아온다.
- **`run_step()` 함수:** 단계 명과 명령을 로그로 남기고 `subprocess.run(check=True)`로 실패 시 즉시 중단한다.
- **모드 스위치:** `--skip-embedding-stage`, `--full-faiss-rebuild`, `--skip-faiss-build` 등 조건문으로 Step 4 동작을 바꿀 수 있다.
- **상태 파일:** `record_chunk_snapshot()`이 `.cache/chunk_hashes.json`을, `write_pending_ids()`가 `.cache/pending_updates.json`을 관리한다.

**Meta Review:** run_pipeline.py가 각 스텝을 어떻게 구동하고 예외 케이스를 다루는지 충분히 설명했는지 확인 ✅

### Resume 파일 네이밍 규칙 (`rename_resumes.py`)

| Reasoning | Action |
|-----------|--------|
| 업로드된 이력서 파일명을 일관된 규칙으로 정리해야, 이후 CSV 매핑(Talent_ID ↔ 파일)과 수작업 검수가 쉬워진다. | `rename_resumes.py`가 PDF 첫 페이지의 한글 이름과 매핑 CSV를 이용해 규칙적인 파일명을 생성한다. |

- **패턴**
  - 정규식: `^[A-Z0-9-]+_[A-Z]{2,4}_\d{4}_v\d+\.pdf$`
  - 예시 파일명:
    ```text
    TAL-001_KHS_2025_v1.pdf
    TAL-023_LHJ_2025_v2.pdf
    TMP-KHS_KHS_2025_v1.pdf   # Talent_ID 매핑이 없을 때 fallback
    ```
  - 형식: `<prefix>_<initials>_<year>_v<version>.pdf`
    - `prefix`: Talent_ID (`TAL-001`) 또는 `fallback-prefix`(`TMP`) + 초성 조합
    - `initials`: 성/이름 초성을 한글 코드에 따라 영문자로 매핑 (`김호숙` → `KHS`)
    - `year`: 변환 연도 (기본 `datetime.now().year`)
    - `version`: 같은 prefix/initials/year 조합이 이미 존재하면 1씩 증가
- **매핑 CSV**
  - 인자 예시:
    ```bash
    python automation_pipeline/rename_resumes.py \
      --dirs resume \
      --mapping automation_pipeline/evaluation_Interpreter_Profile_Table_Data.csv:Name:Talent_ID:2 \
      --mapping translator_19_resume_eval_merged.csv:name:Talent_ID \
      --fallback-prefix TMP
    ```
  - `load_mappings()`가 각 CSV에서 `name_col`과 `id_col`을 읽어 `"이름" → "Talent_ID"` dict를 만든 뒤, 이름이 매핑 테이블에 있으면 `prefix = Talent_ID`, 없으면 `prefix = TMP-초성` 형태로 파일명을 생성한다.
  - 대시보드 `/upload/resume`에서 업로드 후 `rename_resumes()`를 자동 호출해 이 규칙을 적용하므로, 운영자는 `resume/` 안 파일명을 보고도 누구 이력서인지 바로 식별할 수 있다.

**Meta Review:** 네이밍 규칙의 패턴/예시/매핑 CSV 관계가 명확히 설명되었는지 확인 ✅

## 6. Change Detection & Incremental Embedding

| Reasoning | Action |
|-----------|--------|
| 대규모 전체 재빌드를 피하고, 변경된 인재만 신속히 반영해야 한다. | 해시 기반 변경 감지 + pending 큐 + `incremental_update.py`로 FAISS를 부분 갱신한다. |

### 해시 계산 (`change_detector.py`)

- `compute_talent_signatures(chunk_csv)`가 `talent_id`별로 `chunk_ids`와 `text_chunk`를 결합하여 `sha256` 해시(`chunk_hash`, `content_hash`)를 만든다.
- 이전 스냅샷(`.cache/chunk_hashes.json`)과 비교해 달라진 인재 ID만 `diff_signatures()`가 반환한다.
- 변경 리스트는 `.cache/pending_updates.json`에 `{"pending": [...], "updated_at": ...}` 구조로 저장되어 여러 배치에서 누적된다.

- **코드/데이터 예시**
  ```python
  # change_detector.compute_talent_signatures() 내부 개념
  grouped = df.groupby("talent_id")
  signatures = {}
  for talent_id, group in grouped:
      ids = "|".join(str(cid).strip() for cid in group["chunk_id"] if str(cid).strip())
      text = "\n".join(str(t) for t in group["text_chunk"])
      signatures[str(talent_id)] = {
          "chunk_hash": hashlib.sha256(ids.encode("utf-8")).hexdigest(),
          "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
          "chunk_count": len(group),
      }
  ```
  ```json
  // .cache/chunk_hashes.json 예시
  {
    "TAL-001": {
      "chunk_hash": "e3b0c44298fc1c149afbf4c8996fb924...",
      "content_hash": "5d41402abc4b2a76b9719d911017c592...",
      "chunk_count": 12
    },
    "TAL-023": {
      "chunk_hash": "9c1185a5c5e9fc54612808977ee8f548...",
      "content_hash": "2e7d2c03a9507ae265ecf5b5356885a5...",
      "chunk_count": 8
    }
  }
  ```
  - 같은 `talent_id`에 대해 chunk 구성이나 텍스트 중 하나라도 바뀌면 두 해시 값이 달라져 `diff_signatures()`에서 “변경된 인재”로 감지된다.
  - 새로운 인재(`TAL-999`)는 이전 스냅샷에 키가 없으므로 자동으로 변경 집합에 포함된다.

### Incremental Worker (`incremental_update.py`)

1. `.locks/vector.lock` 파일락으로 동시 실행을 차단.
2. `interpreter_chunks.csv`에서 대상을 필터링하고 LangChain `Document`로 변환.
3. 기존 FAISS 인덱스를 불러와 동일 `chunk_id`를 삭제하고 새 임베딩으로 재삽입한다(삭제 대상이 없으면 noop).
4. 성공 시 pending 큐에서 처리된 인재를 제거하고 `faiss_ollama_index/manifest.json`의 `last_incremental_run`, chunk 카운트, 벡터 차원 정보를 갱신한다.
5. 필요하면 `--talent-id <ID>` 옵션으로 특정 인재만 수동 지정하거나 `--dry-run`으로 영향 범위를 검사할 수 있다.

### 전체 재빌드 조건

- `--full-faiss-rebuild` 사용 시 Step 4가 한 번에 FAISS까지 다시 만든다.
- Incremental 모드에서 인덱스가 없거나 오류 발생 시 자동으로 풀빌드 fallback 수행.

**Meta Review:** 해시 구조, pending 큐, incremental worker 흐름, 재빌드 조건을 모두 커버했는지 확인 ✅

### 자주 받는 질문 (Change Detection)

1. **Q:** “어떤 수준의 변경에서 해시가 달라지나요?”  
   **A:** `chunk_hash`는 `chunk_id` 목록 순서가, `content_hash`는 `text_chunk` 전체 내용이 바뀌면 달라진다. 작은 오탈자도 `sha256` 결과가 달라져 변경으로 감지된다.
2. **Q:** “새로운 인재는 어떻게 처리되나요?”  
   **A:** 이전 스냅샷에 존재하지 않던 `talent_id`는 `diff_signatures()`의 마지막 루프에서 자동으로 `changed` 집합에 추가된다.
3. **Q:** “pending 파일이 손상되면?”  
   **A:** `read_pending_ids()`가 JSONDecodeError를 무시하고 빈 리스트를 반환하므로, 필요시 파일을 삭제한 뒤 `record_chunk_snapshot()`을 다시 실행하면 된다.

**Meta Review:** 실제 사용자가 가질 만한 해시/큐 관련 질문에 답을 추가했는지 확인 ✅

## 7. Artifact Publishing & Remote Sync

| Reasoning | Action |
|-----------|--------|
| 프로덕션 서비스는 동일한 데이터·벡터를 공유해야 하므로, 배포 단계를 표준화해야 한다. | S3 스냅샷 + SSM RunCommand + 원격 sync 스크립트 체인으로 일관된 배포를 구현한다. |

1. **S3 스냅샷 분류** (`run_pipeline.upload_artifacts_to_s3`)
   - `structured`: `translator_19_resume_eval_merged.csv`, `resume_data.csv`, `profile_eval_merged_4add.csv`.
   - `filtering`: `interpreter_chunks.csv`, `interpreters.csv`, `interpreters.json`, `industry_project_medians.json`.
   - `vector_index`: `faiss_ollama_index/` 디렉터리 전체.
   - `meta`: 존재할 경우 `env.list`.
2. **타임스탬프 전파**
   - 업로드 시점의 UTC 타임스탬프가 `{timestamp}` 자리로 반환되어 SSM 명령 템플릿(`SSM_SYNC_COMMAND`)에 들어간다.
3. **SSM RunCommand**
   - `SSM_SYNC_INSTANCE_ID`에 지정된 호스트로 `trigger_ssm_sync()`가 `AWS-RunShellScript` 문서를 호출한다.
   - `--ssm-wait` 옵션을 켜면 완료까지 상태를 polling한다.
4. **Remote Sync Script** (`scripts/sync_main_server_from_s3.sh`)
   - 인자: `<timestamp>`.
   - 기본 경로: `/home/ec2-user/communilab/Draft_4th/deployment/backend/api/data` 및 `/home/ec2-user/communilab/Draft_4th/deployment/faiss_ollama_index`.
   - `aws s3 sync structured/... -> DATA_DIR`, `filtering/... -> DATA_DIR`, `vector_index/... -> VECTOR_DIR`.
   - `COMMUNI_RESTART_SERVICE`가 1이면 Docker compose (`docker compose restart backend`) 또는 systemd(`systemctl restart communi-backend`)를 통해 API를 재기동한다.

**Meta Review:** 업로드 카테고리, 타임스탬프, SSM 호출, 원격 스크립트 동작 및 재기동 로직을 모두 설명했는지 확인 ✅

## 8. Automation, Monitoring, and Ops

| Reasoning | Action |
|-----------|--------|
| 운영자는 반복 작업을 자동화하고, 실패 지점을 즉시 파악할 수 있어야 한다. | 감시 스크립트, 로그 위치, 검증 명령을 제공한다. |

- **Directory Watcher:** `watch_and_update.py --watch resume --watch word_docs --watch structured`처럼 입력/중간 산출 디렉터리를 등록하면 변경 사항을 debounce(기본 idle 15초, 최소 120초 간격) 후 `python automation_pipeline/run_pipeline.py`(Step2~4, 해시 비교, 증분 워커 포함)를 재실행한다. 확장자 필터는 기본으로 `.pdf/.doc/.docx/.csv/.json`만 트리거하며, 사용 전 `pip install watchdog`이 필요하다.
- **SSM 호출 검증:** `aws sts get-caller-identity`로 자격증명 확인 → `python automation_pipeline/ssm_sync.py --instance-id ... --command "/opt/communi/bin/sync_from_s3.sh <ts>"`로 단일 명령 테스트.
- **Logs & Checks**
  - 파이프라인: 터미널 출력 및 `logs/`.
  - 업로드: `aws s3 ls s3://communilab-artifacts-2025/snapshots/prod/structured/`.
  - 벡터 인덱스 Health: `.cache/pending_updates.json` pending 수가 0인지 확인.
  - 원격 동기화: `journalctl -u communi-backend`, `/var/log/messages` 안 `[sync_from_s3]` 태그 또는 `docker compose logs backend`.

**Meta Review:** 자동화 도구, 자격증명 검증, 모니터링 포인트가 모두 포함되었는지 확인 ✅

## 9. Usage Scenarios & Commands

| Scenario | Action Plan |
|----------|-------------|
| **전체 파이프라인 실행** | `python automation_pipeline/run_pipeline.py --word-dir word_docs --resume-dir resume --artifact-s3-bucket communilab-artifacts-2025 --ssm-instance-id i-0c63676799482bcd8` |
| **임시 Word→PDF만 수행** | `python automation_pipeline/step1_word_to_pdf.py --input-dir word_docs --output-dir pdf_docs --page-count-json pdf_counts.json` |
| **조각 생성만, 임베딩 건너뛰기** | `python automation_pipeline/run_pipeline.py --skip-faiss-build --skip-embedding-stage` 혹은 `step4_chunk_and_embed.py --skip-embeddings` |
| **변경 인재만 임베딩** | `python automation_pipeline/incremental_update.py --pending-file .cache/pending_updates.json --faiss-dir faiss_ollama_index` |
| **원격 동기화 수동 재실행** | `aws ssm send-command --instance-ids i-0c63676799482bcd8 --document-name AWS-RunShellScript --parameters commands='["/opt/communi/bin/sync_from_s3.sh 20241007T091200Z"]'` |
| **웹 대시보드 구동** | `FLASK_SECRET_KEY=dev python app.py` (또는 `docker run -p 8001:8001 communilab-pipeline`) |

```bash
# 단발성 전체 파이프라인 실행
python automation_pipeline/run_pipeline.py --faiss-dir faiss_ollama_index

# Flask 웹 대시보드 실행
FLASK_SECRET_KEY=dev python app.py

# 감시자 실행(새 문서 업로드 시 Step2~4 자동 실행)
python automation_pipeline/watch_and_update.py \
  --watch resume --watch word_docs --watch structured \
  --pipeline-arg --skip-final-merge \
  --log-file watcher.log

# pending 리스트 기반 증분 임베딩만 갱신
python automation_pipeline/incremental_update.py \
  --pending-file .cache/pending_updates.json \
  --chunk-csv interpreter_chunks.csv \
  --faiss-dir faiss_ollama_index
```

**환경 변수 체크리스트**

- `OLLAMA_HOST`, `OLLAMA_MODEL`
- `INFERENCE_PROFILE_ARN`, `BEDROCK_ENDPOINT_URL`
- `ARTIFACT_S3_BUCKET`, `ARTIFACT_S3_PREFIX`
- `SSM_SYNC_INSTANCE_ID`, `SSM_SYNC_COMMAND`, `SSM_SYNC_REGION`
- `COMMUNI_*` (원격 동기화 스크립트용 데이터/벡터/서비스 경로)

**Meta Review:** 대표적인 실행 시나리오와 필요한 환경 설정을 모두 나열했는지 확인 ✅

## 10. Operational Tips & Validation

- **Bedrock 환경**: `.env`에 AWS 키, Region, Bedrock 엔드포인트, Inference Profile ARN을 채운 뒤 `source`하여 Step2를 실행하면 인증 오류를 예방할 수 있다.
- **재처리 비용 관리**: Step2는 시간이 많이 들고 비용이 높으므로 `resume_data.csv`를 항상 백업한 뒤 변경된 이력서만 다시 처리한다.
- **Step3 검증**: `profile_eval_merged_4add.csv`에서 `Talent_ID` 중복 여부가 로그로 표시된다. 예상치 못한 중복이 보이면 원본 `evaluation_*` CSV를 점검한다.
- **Step4 검증**:
  - `interpreter_chunks.csv`의 행 수(`chunk_id` 개수)와 `faiss_ollama_index/manifest.json`의 `num_chunks`가 일치해야 한다.
  - `interpreters.csv`에 `has_medical_expertise`, `has_legal_experience` 등 Boolean 컬럼이 추가되었는지 확인한다.
  - `faiss_ollama_index/` 안에 `index.faiss`, `index.pkl`, `manifest.json`이 모두 있어야 검색 서비스가 바로 로드할 수 있다.
- **디렉터리 정리**: `word_docs/`, `pdf_docs/`, `resume/`, `resume_images/`, `evaluation_*`, `translator_6_resume_eval_merged.csv` 등 입력 파일이 루트에 존재하는지 실행 전 확인한다.

**Meta Review:** 운영 팁과 검증 포인트를 명시했는지 확인 ✅

## 11. Troubleshooting & FAQ

| Symptom | Reasoning | Action |
|---------|-----------|--------|
| SSM 명령이 실행되지 않음 | 자격증명/인스턴스 ID 누락, `{timestamp}` 미치환 | `aws sts get-caller-identity`로 인증 확인 → `SSM_SYNC_COMMAND` 템플릿에 `{timestamp}` 포함 여부 점검 → `run_pipeline.py --ssm-timestamp <ts>`로 재시도 |
| 벡터가 오래된 내용 반환 | 변경 감지 실패 또는 pending 큐 미처리 | `.cache/chunk_hashes.json` 삭제 후 `run_pipeline.py --full-faiss-rebuild` 실행, 혹은 `incremental_update.py --talent-id <id>`로 강제 갱신 |
| Chunk CSV 누락 컬럼 에러 | Step 3 출력에 신규 컬럼이 없음 | `translator_19_resume_eval_merged.csv`에 `pjt_*` 컬럼이 있는지 확인하고, `step3_profile_eval_merge.py` 옵션으로 열 이름을 맞춘다. |
| Sync 스크립트 실패 | `aws s3 sync` 실패, 경로 권한 없음 | `/opt/communi/bin/sync_from_s3.sh` 로그에서 오류 확인 → `COMMUNI_DATA_DIR`, `COMMUNI_VECTOR_DIR` 권한과 존재 여부 점검 → 필요 시 `sudo` 권한으로 선행 실행 |

**Meta Review:** 가장 빈번한 오류와 해결 절차가 포함되었는지 확인 ✅

## 12. Key Code Components & Responsibilities

| File | 역할 | 주요 함수 / 기술 |
|------|------|------------------|
| `run_pipeline.py` | 파이프라인 오케스트레이션, 옵션 파싱, 단계 실행, S3/SSM 후처리 | `run_step`, `upload_artifacts_to_s3`, `trigger_ssm_sync` 호출 |
| `watch_and_update.py` | 디렉터리 변경 감지 및 배치 실행 | `watchdog.observers.Observer`, `PipelineScheduler`(스레드/디바운싱) |
| `step1_word_to_pdf.py` | Word → PDF 변환 및 페이지 카운트 | LibreOffice CLI, PyPDF2 |
| `step2_resume_csv.py` | PDF 텍스트/이미지 추출, Bedrock 호출, JSON 파싱 | PyMuPDF, Pillow, boto3 Bedrock, Transformers tokenizer |
| `step3_profile_eval_merge.py` | 피드백/프로필 병합 및 CSV 생성 | Pandas groupby/merge |
| `step4_chunk_and_embed.py` | 산업 조각 생성, LangChain 문서화, Ollama 임베딩, FAISS 저장 | LangChain, requests, FAISS |
| `change_detector.py` | 조각 해시 생성, pending 큐 관리 | SHA-256, JSON state |
| `incremental_update.py` | pending 인재만 재임베딩 | LangChain FAISS delete/insert, 파일 락(fcntl) |
| `scripts/sync_main_server_from_s3.sh` | S3 스냅샷 동기화, Docker/systemd 재시작 | `aws s3 sync`, `docker compose restart`, `systemctl restart` |

**Meta Review:** 각 파일이 어떤 기능을 맡는지, 관련 기술까지 표로 정리했는지 확인 ✅

## 13. Additional Q&A

1. **Q:** “LLM 호출 비용을 줄이려면?”  
   **A:** `step2_resume_csv.py`에서 `--resume-dir`을 기존 PDF 캐시에 맞추고, `resume_data.csv`를 버전 관리하여 변경된 PDF만 재처리한다. 또한 Bedrock 호출 전 `tokenizer`로 토큰 수를 측정해 15k 토큰 이상 문서는 수동 검토하도록 분기할 수 있다.
2. **Q:** “벡터 인덱스를 다른 모델로 바꾸고 싶다.”  
   **A:** `step4_chunk_and_embed.py`의 `--ollama-model` 플래그와 `env.list`의 `OLLAMA_MODEL`을 수정하면 된다. 모델 차원 수가 변하면 기존 FAISS 인덱스를 삭제하고 `--full-faiss-rebuild`를 수행해야 한다.
3. **Q:** “동기화 스크립트가 다른 경로를 써야 한다.”  
   **A:** `/opt/communi/bin/sync_from_s3.sh` 내 `COMMUNI_DATA_DIR`, `COMMUNI_VECTOR_DIR`, `COMMUNI_DOCKER_COMPOSE_DIR`, `COMMUNI_DOCKER_SERVICE` 환경변수를 덮어쓰면 된다. `SSM_SYNC_COMMAND`는 동일하게 `{timestamp}` 인자를 전달하므로 변경할 필요가 없다.
4. **Q:** “watch_and_update.py 사용 시 중복 실행이 걱정된다.”  
   **A:** 스크립트 내부 `PipelineScheduler`가 `settle_seconds`(기본 15초)와 `min_interval`(기본 120초)을 적용해 연속 이벤트를 자동 디바운싱한다. 대량 복사 작업 전에는 `--settle-seconds`를 더 크게 설정하면 안전하다.

**Meta Review:** 사용자가 자주 묻는 기술적 질문(LLM 비용, 모델 교체, 경로 변경, 자동화)마다 구체적 답변을 추가했는지 확인 ✅

## 14. Roadmap & References

| 항목 | 설명 | 참고 문서 |
|------|------|-----------|
| SSOT(JSON) 기반 섹션 해시 | `vector_update.md` PRD에 정의된 대로 산업/역할별 SSOT JSON 구조를 만들고, chunk 해시 대신 섹션 해시를 사용해 증분 정확도를 높인다. | `automation_pipeline/vector_update.md` |
| `run_pipeline.py --incremental-only` | 기존 조각 파일을 그대로 두고 pending 큐 + Incremental Worker만 실행하는 경량 모드 추가. | `AUTOMATION_STATUS.md` |
| Artifact 버저닝/헬스체크 | S3 버저닝 + DynamoDB 락 + health check 스크립트 도입으로 운영 안정성 강화. | `PIPELINE_OVERVIEW.md` |
| Telemetry/Alerting | watcher, pipeline, SSM sync 결과를 단일 JSON(S3) 또는 Slack Webhook으로 리포트해 모니터링 자동화. | 내부 Notion PRD |
| 추가 참고 문서 | 노트북/PRD 기반 파이프라인 요약. | `NOTEBOOK_WORKFLOW.md`, `INTERPRETER_EMBEDDING_PIPELINE.md`, `RESUME_TO_EMBED_PRD.md`, `WORKLOG.md` |

**Meta Review:** 향후 과제와 참고 문서를 표 형태로 정리했는지 확인 ✅

## 15. Notebook Workflow (Legacy venv Path)

| Reasoning | Action |
|-----------|--------|
| 초기 POC는 세 개의 Jupyter 노트북으로 동일한 작업(청킹·플래그·임베딩)을 수행했으므로, 해당 순서와 의존 파일을 문서화해 두어야 한다. | 아래 표와 절차를 통해 `1_chunking_meta.ipynb` → `3_add_specialty_flags.ipynb` → `2_embedding.ipynb` 실행 방법을 정리한다. (이전 단계인 Word→PDF, PDF→CSV, 평가 병합은 `NOTEBOOK_WORKFLOW.md` 또는 본 문서의 Step 1~3을 참조) |

### 사전 준비

- Python 3.9+ 가상환경 활성화, `pip`/`wheel` 최신화.
- 최종 통역사 CSV(`translator_final_0924.csv` 등)가 노트북 루트(`Draft_4th/deployment/`)에 있고 `Talent_ID`, `pjt_*`, `Has_Certificate` 컬럼이 존재해야 한다.
- Ollama 엔드포인트 `http://54.80.195.41:11434`(모델 `bge-m3`) 가동 여부, 디스크 용량(FAISS 수백 MB)을 확인한다.

| 순서 | 노트북 | 주요 목적 | 입력 | 출력 |
|------|--------|-----------|------|-------|
| 1 | `1_chunking_meta.ipynb` | 프로젝트 청크(`interpreter_chunks.csv`)와 통역사 메타(`interpreters.csv`) 생성 | `translator_final_0924.csv` | `interpreter_chunks.csv`, `interpreters.csv` |
| 2 | `3_add_specialty_flags.ipynb` | 의료·법률 등 전문 플래그 추가 | `deployment/interpreters.csv` | 덮어쓴 `deployment/interpreters.csv` |
| 3 | `2_embedding.ipynb` | Ollama 임베딩 + 로컬 FAISS 인덱스 생성 | `interpreter_chunks.csv`, Ollama API | `faiss_ollama_index/` |

### 15.1 `1_chunking_meta.ipynb`

1. **Cell 0 – 청킹/메타 생성:** `PJT_COLUMN_MAPPING` 기반으로 18개 산업군을 돌며 `build_project_chunks()`와 `build_interpreters_meta()`를 실행, `interpreter_chunks.csv`와 `interpreters.csv` 저장.
2. **Cell 1 – 결측 채우기:** `primary_specializations` 컬럼이 비어 있으면 기본값(예: `국방/안보/방위산업/무기`)으로 채운 뒤 UTF-8-SIG로 저장. Pandas 3.x에서는 `inplace` 대신 대입식을 사용.
3. **Cell 2 – Unique client + 산업 요약:** `collect_unique_clients()`로 `unique_clients` 업데이트, 산업별 요약을 JSON(`industry_client_summary`)으로 만들어 `interpreters.csv`에 병합.
4. **Cell 3 – 장문 텍스트 병합:** 원본 CSV의 `work_experience`, `certifications`, `other_details`를 `talent_id` 기준으로 join.
5. **Cell 4 – Legacy client 추출:** 개선 파이프라인(Cell 2)을 썼다면 실행하지 않는 것이 안전.
6. **Cell 11 – 토큰 길이 분석(선택):** `AutoTokenizer('BAAI/bge-m3')`로 특정 텍스트의 토큰 수를 확인해 chunk 크기 튜닝에 활용.

> 완료 후 `interpreter_chunks.csv`와 `interpreters.csv`에서 `unique_clients`, `industry_client_summary`, 장문 텍스트 컬럼이 채워졌는지 점검.

### 15.2 `3_add_specialty_flags.ipynb`

1. `deployment/` 폴더가 없으면 생성, 최신 `interpreters.csv`를 `cp interpreters.csv deployment/`로 복사.
2. 단일 코드 셀에서 키워드 기반 함수(`flag_medical`, `flag_legal`, `flag_semiconductor`, `flag_defense`, `flag_top_diplomacy`, `flag_it_inhouse`)를 정의하고 `df.apply(..., axis=1)`로 불리언 컬럼 생성 후 같은 경로로 저장.
3. `df[['talent_id','name',...]].head()`로 결과 확인 후 필요한 경우 루트 경로로 재복사.

> 새로운 전문 분야를 추가하려면 동일 패턴으로 함수와 컬럼을 확장하면 된다.

### 15.3 `2_embedding.ipynb`

1. **Cell 1 – 의존성 설치:** `!pip install transformers langchain faiss-cpu==1.7.3 ...` (새 venv일 때만).
2. **Cell 0 – 임베딩/저장:** `OllamaEmbeddings`가 REST API(`/api/embeddings`)를 호출해 `Document` 리스트를 벡터화하고, `FAISS.from_documents(...).save_local("faiss_ollama_index")`로 저장.
3. **결과 확인:** `faiss_ollama_index/` 폴더(`index.faiss`, `index.pkl`)가 생성됐는지, 샘플 질의로 품질을 검증.

### 후속 작업

- 산출물(`interpreters.csv`, `interpreter_chunks.csv`, `faiss_ollama_index/`)을 버전 관리하거나 안전한 위치에 보관.
- 여러 노트북이 같은 CSV를 공유하므로 경로(예: `deployment/interpreters.csv`)를 통일하거나 심볼릭 링크를 사용.
- Ollama 호출에는 명시적 타임아웃/재시도가 없으므로 장시간 배치 실행 시 `requests.post(..., timeout=60)` 같은 보호 장치를 고려.
- 노트북 기반 워크플로우는 `step4_chunk_and_embed.py`/`incremental_update.py`로 대체되었지만, 실험이나 비상 조치 시 참고용으로 유지한다.

**Meta Review:** 노트북 워크플로우(사전 준비, 순서, 각 셀 역할, 후속 작업)가 충분히 설명되었는지 확인 ✅

---

모든 섹션은 Reasoning/Action/Review 구조를 통해 작성 후 검토되었으며, 추가 설명이 필요한 영역이 없는지 단계별로 확인했다. 이 문서를 최신 상태로 유지하려면 파이프라인 스크립트 변경 시 해당 섹션을 업데이트하고 Review 체크리스트를 다시 수행하면 된다.
