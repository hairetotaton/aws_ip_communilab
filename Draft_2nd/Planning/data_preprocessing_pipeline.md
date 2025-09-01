# 통역사 메타데이터 생성을 위한 데이터 전처리 파이프라인

## 개요

통역사 추천 시스템의 메타데이터 저장소에 데이터를 적재하기 위한 데이터 전처리 방법론과 파이프라인 설계 문서입니다.

## 1. 원본 데이터 소스 분석

### 1.1 데이터 유형별 분류

| 데이터 소스 | 형태 | 전처리 복잡도 | 추천 접근법 |
|------------|------|---------------|------------|
| **이력서 파일** | PDF, DOCX, HWP | 높음 | OCR + NLP 파싱 |
| **기본 정보 스프레드시트** | CSV, XLSX | 낮음 | 직접 매핑 |
| **평가 결과** | JSON, CSV | 중간 | 구조화 + 검증 |
| **고객 피드백** | 자유 텍스트, 설문 | 높음 | NLP 감정 분석 |
| **자격증 정보** | 이미지, PDF | 중간 | OCR + 패턴 매칭 |

## 2. 데이터 전처리 파이프라인 설계

### 2.1 단계별 처리 워크플로우

```mermaid
graph TD
    A[원본 데이터] --> B[데이터 수집]
    B --> C[형식 검증]
    C --> D[데이터 정제]
    D --> E[구조화 변환]
    E --> F[품질 검증]
    F --> G[메타데이터 생성]
    G --> H[PostgreSQL 적재]
```

### 2.2 CSV 기반 기본 정보 전처리

**입력 CSV 형태:**
```csv
통역사ID,이름,연락처,언어쌍,전문분야,경력년수,자격증
INT001,김진숙,kim@email.com,한-영-일,의료,5,의료통역사
INT002,박민수,park@email.com,한-영,외교,8,외교통역관
```

**전처리 스크립트 구조:**
```python
def preprocess_basic_info_csv(csv_file_path):
    # 1. CSV 로드 및 인코딩 처리
    df = pd.read_csv(csv_file_path, encoding='utf-8')
    
    # 2. 데이터 정제
    df = clean_contact_info(df)
    df = standardize_language_pairs(df)
    df = normalize_domains(df)
    
    # 3. 메타데이터 구조로 변환
    metadata_records = []
    for _, row in df.iterrows():
        metadata = transform_to_metadata_structure(row)
        metadata_records.append(metadata)
    
    return metadata_records
```

## 3. 이력서 파일 전처리 (복합 데이터)

### 3.1 이력서 파싱 파이프라인

**처리 단계:**
1. **파일 형식 감지** → PDF/DOCX/HWP 구분
2. **텍스트 추출** → OCR/텍스트 파서 적용  
3. **구조화 파싱** → spaCy NLP 모델 사용
4. **정보 추출** → 정규표현식 + ML 모델
5. **검증 및 보정** → 룰 기반 검증

**예시 처리 결과:**
```json
{
  "source_file": "김진숙_이력서.pdf",
  "extraction_confidence": 0.89,
  "parsed_sections": {
    "personal_info": {
      "name": "김진숙",
      "contact": {"email": "kim@email.com", "phone": "010-1234-5678"}
    },
    "experience": [
      {
        "period": "2018-2021",
        "organization": "삼성서울병원",
        "role": "의료통역사",
        "description": "외국인 환자 통역 서비스 제공"
      }
    ],
    "education": [
      {
        "degree": "통번역학과 학사",
        "institution": "한국외국어대학교",
        "year": "2015"
      }
    ]
  }
}
```

## 4. 데이터 품질 관리

### 4.1 검증 규칙

```python
validation_rules = {
    "required_fields": ["name", "contact", "languages"],
    "email_format": r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    "phone_format": r'^\d{2,3}-\d{3,4}-\d{4}$',
    "language_codes": ["ko", "en", "ja", "zh", "fr", "de", "es"],
    "domain_whitelist": ["medical", "legal", "business", "diplomatic", "technical"]
}

def validate_interpreter_data(data):
    errors = []
    
    # 필수 필드 검증
    for field in validation_rules["required_fields"]:
        if field not in data or not data[field]:
            errors.append(f"Missing required field: {field}")
    
    # 형식 검증
    if "email" in data["contact"]:
        if not re.match(validation_rules["email_format"], data["contact"]["email"]):
            errors.append("Invalid email format")
    
    return errors
```

### 4.2 데이터 정제 함수

```python
def clean_and_normalize_data(raw_data):
    cleaned = {}
    
    # 이름 정제 (공백, 특수문자 제거)
    cleaned["name"] = re.sub(r'[^\w\s가-힣]', '', raw_data["name"]).strip()
    
    # 연락처 정제
    cleaned["contact"] = {
        "email": raw_data["email"].lower().strip(),
        "phone": re.sub(r'[^\d-]', '', raw_data["phone"])
    }
    
    # 언어 쌍 표준화
    language_pairs = raw_data["languages"].split("-")
    cleaned["languages"] = [lang.strip().lower() for lang in language_pairs]
    
    # 전문 분야 매핑
    domain_mapping = {
        "의료": "medical_pharmaceutical",
        "법률": "legal",
        "외교": "diplomatic",
        "비즈니스": "business_commercial"
    }
    cleaned["domains"] = [
        {"name": domain_mapping.get(domain, domain), "confidence": 1.0}
        for domain in raw_data["specialties"].split(",")
    ]
    
    return cleaned
```

## 5. 배치 처리 시스템

### 5.1 데이터 수집 스케줄러

```python
class DataIngestionScheduler:
    def __init__(self):
        self.processors = {
            ".csv": CSVProcessor(),
            ".xlsx": ExcelProcessor(), 
            ".pdf": PDFResumeProcessor(),
            ".docx": DocxResumeProcessor()
        }
    
    async def process_data_directory(self, input_dir):
        """디렉토리 내 모든 파일을 배치 처리"""
        files = glob.glob(f"{input_dir}/**/*", recursive=True)
        
        # 파일 유형별 그룹화
        file_groups = defaultdict(list)
        for file_path in files:
            ext = Path(file_path).suffix.lower()
            if ext in self.processors:
                file_groups[ext].append(file_path)
        
        # 비동기 배치 처리
        all_results = []
        for ext, file_list in file_groups.items():
            processor = self.processors[ext]
            results = await processor.process_batch(file_list)
            all_results.extend(results)
        
        return all_results
```

### 5.2 데이터베이스 적재

```python
async def bulk_insert_metadata(processed_records):
    """메타데이터 배치 적재"""
    
    insert_query = """
    INSERT INTO interpreters (interpreter_id, metadata, created_at)
    VALUES (%(interpreter_id)s, %(metadata)s, %(created_at)s)
    ON CONFLICT (interpreter_id) 
    DO UPDATE SET 
        metadata = EXCLUDED.metadata,
        updated_at = NOW()
    """
    
    # 배치 데이터 준비
    batch_data = []
    for record in processed_records:
        batch_data.append({
            "interpreter_id": str(uuid.uuid4()),
            "metadata": json.dumps(record["metadata"]),
            "created_at": datetime.utcnow()
        })
    
    # 배치 실행
    async with database.transaction():
        await database.execute_many(insert_query, batch_data)
```

## 6. 권장 데이터 준비 방법

### 6.1 우선순위별 데이터 준비

**1단계: 기본 정보 (CSV 형태)**
```csv
통역사ID,이름,이메일,전화번호,주언어,보조언어,전문분야1,전문분야2,경력년수,가용시간
INT001,김진숙,kim@email.com,010-1234-5678,Korean,English,Medical,Pharmaceutical,5,weekday_9to6
INT002,박민수,park@email.com,010-2345-6789,Korean,English,Legal,Business,8,flexible
```

**2단계: 상세 프로필 (JSON 형태)**
```json
{
  "interpreter_id": "INT001",
  "detailed_profile": {
    "certifications": [
      {"name": "의료통역사", "issuer": "KMIA", "date": "2020-03-15"}
    ],
    "education": [
      {"degree": "통번역학과", "school": "한국외대", "year": 2015}
    ],
    "experience_details": [
      {
        "company": "삼성서울병원",
        "period": "2018-2021", 
        "projects": 127,
        "satisfaction": 4.8
      }
    ]
  }
}
```

**3단계: 이력서 파일**
- PDF/DOCX 형태로 수집
- 자동 파싱 후 수동 검토 및 보정

### 6.2 데이터 품질 체크리스트

- [ ] **필수 정보 완성도**: 이름, 연락처, 언어쌍 (100%)
- [ ] **형식 표준화**: 이메일, 전화번호, 날짜 형식 통일
- [ ] **도메인 매핑**: 전문분야를 시스템 카테고리로 매핑
- [ ] **중복 제거**: 동일 통역사 중복 등록 방지
- [ ] **검증 완료**: 자격증, 경력 사항 검증

## 7. 실행 가이드

### 7.1 데이터 준비 순서

1. **기본 스프레드시트 작성** (CSV/Excel)
2. **데이터 정제 스크립트 실행**
3. **품질 검증 및 오류 수정**
4. **배치 처리로 데이터베이스 적재**
5. **메타데이터 구조 검증**

### 7.2 도구 및 라이브러리

```bash
# 필수 Python 패키지
pip install pandas numpy
pip install spacy
pip install PyPDF2 python-docx
pip install psycopg2-binary
pip install asyncpg
pip install pydantic

# spaCy 한국어 모델
python -m spacy download ko_core_news_lg
```

이 파이프라인을 통해 다양한 형태의 원본 데이터를 체계적으로 전처리하여 PostgreSQL 메타데이터 저장소에 적합한 구조화된 형태로 변환할 수 있습니다.