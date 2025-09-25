import boto3
import json
import pandas as pd
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
import warnings
import re
import pickle
import psycopg2
import numpy as np
from psycopg2 import extras # For DictCursor
from sklearn.metrics.pairwise import cosine_similarity # 코사인 유사도 계산용
warnings.filterwarnings('ignore')

# from embedding import OllamaEmbeddings # 기존 임베딩 모델
# OllamaEmbeddings는 LLM 호출과 별개로 임베딩 벡터를 생성하는 모델이라고 가정
# LLM 호출을 위한 클라이언트는 별도로 정의

# --- 설정값 (파일 상단에 추가) ---
# OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434") # 환경 변수에서 가져오거나 기본값
# OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "bge-m3") # 환경 변수에서 가져오거나 기본값
# ---

import faiss
# from embedding import OllamaEmbeddings # 이 부분은 OllamaEmbeddings 클래스 정의에 따라 달라짐

# Load the FAISS index and model
# These should ideally be loaded once when the service starts
FAISS_INDEX_PATH = "faiss_ollama_index/index.faiss"
FAISS_PKL_PATH = "faiss_ollama_index/index.pkl"
# EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" # Example model

# Global variables to store the loaded index and model
faiss_index = None
embedding_model = None # OllamaEmbeddings 인스턴스
interpreter_faiss_map = {} # Talent_ID -> FAISS ID 매핑

# --- LLM 클라이언트 (예시) ---
# 실제 환경에서는 Bedrock, OpenAI 등의 클라이언트를 사용
class MockLLMClient:
    def invoke(self, prompt: str) -> str:
        # LLM 응답을 모의(Mock)합니다. 실제 LLM은 이 프롬프트를 분석하여 점수를 반환합니다.
        # 이 부분은 LLM 프롬프트 구성에 따라 동적으로 점수를 반환하도록 더 정교하게 만들 수 있습니다.
        print("--- Mock LLM Invoked ---")
        print(f"Prompt snippet: {prompt[:500]}...") # 프롬프트 일부 출력
        return json.dumps({
            "expertise_score": 85,
            "experience_score": 90,
            "reliability_score": 95,
            "accuracy_score": 88,
            "target_industry_fit_score": 92,
            "final_overall_score": 90 # LLM이 최종 점수도 산출한다고 가정
        })

# --- 임베딩 모델 (예시) ---
# 실제 OllamaEmbeddings 클래스 또는 다른 임베딩 모델 사용
class MockEmbeddingModel:
    def embed_query(self, text: str) -> List[float]:
        # 텍스트를 임베딩 벡터로 변환하는 모의 함수
        print(f"--- Mock Embedding Query: {text[:50]}...")
        return np.random.rand(768).tolist() # 임의의 벡터 반환 (차원 수는 실제 모델에 맞게)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        # 여러 텍스트를 임베딩 벡터 리스트로 변환하는 모의 함수
        print(f"--- Mock Embedding Documents: {len(texts)} docs...")
        return [np.random.rand(768).tolist() for _ in texts]

# --- DB 연결 및 데이터 로딩 (기존 코드 유지) ---
# ... (get_db_connection, get_all_interpreters_from_db 함수) ...

# --- FAISS 인덱스 로딩 (수정) ---
def load_faiss_index_and_model():
    global faiss_index, embedding_model, interpreter_faiss_map
    if faiss_index is None:
        try:
            faiss_index = faiss.read_index(FAISS_INDEX_PATH)
            with open(FAISS_PKL_PATH, 'rb') as f:
                interpreter_faiss_map = pickle.load(f)
            print(f"FAISS index loaded from {FAISS_INDEX_PATH}")
            print(f"Interpreter FAISS map loaded from {FAISS_PKL_PATH}")
        except FileNotFoundError:
            print(f"Warning: FAISS index or PKL file not found. Please ensure they are generated: {FAISS_INDEX_PATH}, {FAISS_PKL_PATH}")
            faiss_index = None
            interpreter_faiss_map = {}
        except Exception as e:
            print(f"Error loading FAISS index or PKL: {e}")
            faiss_index = None
            interpreter_faiss_map = {}

    if embedding_model is None:
        # 실제 OllamaEmbeddings 클래스 또는 다른 임베딩 모델 인스턴스화
        # OLLAMA_HOST, OLLAMA_MODEL 설정값을 사용해야 함
        # embedding_model = OllamaEmbeddings(base_url=OLLAMA_HOST, model=OLLAMA_MODEL)
        embedding_model = MockEmbeddingModel() # 모의 모델 사용
    print("FAISS index and embedding model loaded.")

# 서비스 시작 시 한 번 호출
load_faiss_index_and_model()

# --- 헬퍼 함수들 (새로 추가 또는 수정) ---

def _parse_experience_years(work_period_str: str) -> Optional[int]:
    """경력 문자열에서 연도를 파싱하는 헬퍼 함수 (예: "2016 ~ 현재" -> 9년)"""
    if not work_period_str:
        return None
    
    match_range = re.search(r'(\d{4})\s*~\s*(\d{4}|현재)', work_period_str)
    if match_range:
        start_year = int(match_range.group(1))
        end_year_str = match_range.group(2)
        end_year = datetime.now().year if end_year_str == '현재' else int(end_year_str)
        return end_year - start_year
    
    match_single = re.search(r'(\d{4})', work_period_str)
    if match_single:
        return datetime.now().year - int(match_single.group(1)) # 단일 연도면 해당 연도부터 현재까지
    
    return None

def _meets_experience_criteria(interpreter_profile: Dict[str, Any], required_experience_str: str) -> bool:
    """경력 필터링 기준을 만족하는지 확인하는 헬퍼 함수"""
    if not required_experience_str:
        return True # 기준 없으면 통과

    # required_experience_str 파싱 (예: "10년 이상", "3~5년")
    min_years = 0
    max_years = float('inf')

    if '~' in required_experience_str:
        parts = required_experience_str.replace('년', '').replace(' ', '').split('~')
        min_years = int(parts[0])
        if parts[1] != '이상':
            max_years = int(parts[1])
    elif '이상' in required_experience_str:
        min_years = int(required_experience_str.replace('년 이상', '').strip())
    elif '이하' in required_experience_str:
        max_years = int(required_experience_str.replace('년 이하', '').strip())
    else: # 특정 연도 (예: "5년")
        min_years = int(required_experience_str.replace('년', '').strip())
        max_years = min_years

    total_experience_years = 0
    work_history_chunks = [c for c in interpreter_profile.get('chunks', []) if c['source_type'] == 'WORK_HISTORY']
    for chunk in work_history_chunks:
        parsed_years = _parse_experience_years(chunk.get('text_chunk', ''))
        if parsed_years is not None:
            total_experience_years += parsed_years # 단순 합산 (중복 기간 고려 안함)

    return min_years <= total_experience_years <= max_years

def _get_relevant_text_chunks(interpreter_profile: Dict[str, Any], project_data: Dict[str, Any]) -> str:
    """
    LLM 프롬프트에 포함할 통역사의 관련성 높은 text_chunk들을 선별하여 통합합니다.
    길이 제한은 하지 않고, 연관성 높은 청크만 포함합니다.
    """
    relevant_chunks_text = []
    
    # 프로젝트의 산업 분야와 우선순위 속성을 기반으로 청크 선별
    project_industry_sectors = project_data.get('industry_sectors', [])
    priorities = project_data.get('priorities', [])
    project_description_keywords = project_data.get('project_description', '').lower() # 키워드 추출용

    # 우선순위가 높은 source_type 정의
    priority_source_types = ['WORK_HISTORY', 'INDUSTRY_EXP', 'CLIENT_FEEDBACK', 'COMLAB_FEEDBACK', 'OTHER_DETAILS']

    for source_type in priority_source_types:
        chunks_of_type = [c for c in interpreter_profile.get('chunks', []) if c['source_type'] == source_type]
        
        for chunk in chunks_of_type:
            chunk_text = chunk.get('text_chunk', '')
            
            # 산업 분야 관련성 (INDUSTRY_EXP 청크에 특히 중요)
            if source_type == 'INDUSTRY_EXP':
                if any(sector.lower() in chunk_text.lower() for sector in project_industry_sectors):
                    relevant_chunks_text.append(f"[{source_type} - {chunk.get('source_context', 'N/A')}] {chunk_text}")
                continue # INDUSTRY_EXP는 여기서 처리하고 다음 청크로 넘어감

            # 기타 청크는 프로젝트 설명 키워드 또는 우선순위 속성 관련성으로 판단
            # 모든 청크를 다 넣기보다, 특정 키워드 포함 여부로 필터링 가능 (토큰 제한 없을 경우 모두 포함)
            # 현재는 길이 제한 없으므로, 우선순위 source_type은 모두 포함
            relevant_chunks_text.append(f"[{source_type} - {chunk.get('source_context', 'N/A')}] {chunk_text}")
            
    return "\n\n".join(relevant_chunks_text)

def _construct_llm_prompt(project_data: Dict[str, Any], interpreter_profile: Dict[str, Any]) -> str:
    """LLM 프롬프트를 구성하는 헬퍼 함수"""
    
    # 통역사 프로필 텍스트 선별
    selected_interpreter_text = _get_relevant_text_chunks(interpreter_profile, project_data)

    # 결측치 처리 지침
    missing_value_instruction = "제공된 통역사 프로필 데이터 중 점수나 수치 정보가 없는 경우(결측치)에는 해당 항목을 0점으로 간주하여 평가에 반영하세요."
    
    # 경력 평가 지침
    experience_instruction = "통역사의 경력을 평가할 때는 프로젝트의 연도를 먼저 최신 순으로 고려하고, 연도가 동일할 경우 월을 참고하여 최신 경력에 가점을 부여하세요. 연도나 월 정보가 없는 경력은 동일한 점수로 간주하세요."

    # LLM 프롬프트 본문
    prompt = f"""당신은 통역사 평가 전문가 시스템입니다. 주어진 통역사 프로필과 프로젝트 요구사항을 바탕으로 통역사의 적합도를 평가해야 합니다. 각 평가 항목에 대해 0-100점 사이의 점수를 부여하고, 최종 종합 점수를 산출하여 JSON 객체로 응답하세요.

---
**프로젝트 요구사항:**
- 언어: {project_data.get('project_language', 'N/A')}
- 통역 종류: {project_data.get('interpretation_type', 'N/A')}
- 산업 분야: {', '.join(project_data.get('industry_sectors', []))}
- 필요 경력: {project_data.get('required_experience', 'N/A')}
- 평가항목 우선순위: {', '.join([f"{i+1}순위: {p}" for i, p in enumerate(project_data.get('priorities', []))])}
- 프로젝트 상세 설명: {project_data.get('project_description', 'N/A')}

---
**통역사 프로필:**
- 이름: {interpreter_profile.get('name', 'N/A')}
- 기본 정보: 학교: {interpreter_profile.get('School', 'N/A')}, 고객평가: {interpreter_profile.get('average_client_rating', 'N/A')}, 커뮤니랩평가: {interpreter_profile.get('average_comlab_rating', 'N/A')}, 자격증: {'있음' if interpreter_profile.get('Has_Certificate') else '없음'}, 강의경험: {'있음' if interpreter_profile.get('Has_Lecture_Exp') else '없음'}
- 통합 경력 및 피드백 (텍스트):
{selected_interpreter_text}

---
**평가 항목별 가이드라인:**

{missing_value_instruction}
{experience_instruction}

1.  **전문성 (Expertise)**
    *   정의: 프로젝트 산업 및 기술 요구사항에 대한 통역사의 깊이 있는 지식과 이해도.
    *   평가 기준: 학위, 자격증, 특정 분야의 깊이 있는 지식, 연구/학술 활동, 고난도 전문 프로젝트 참여 이력, 전문 용어 이해도를 종합적으로 평가.
    *   가점 요소: 관련 학위, 특정 분야 자격증, 강의 경험, 고난도 전문 프로젝트 경험.

2.  **경력 (Experience)**
    *   정의: 통역사의 총 경력 기간, 프로젝트 수, 그리고 각 프로젝트의 규모, 중요도, 최신성.
    *   평가 기준: 총 경력 기간, 프로젝트 수, 각 프로젝트의 규모(예: G20, 정상회의), 중요도(예: VIP, 기밀), 그리고 **최신성(최근 프로젝트 기간)**을 종합적으로 평가.
    *   가점 요소: 최근의 대규모/중요 프로젝트, 장기 프로젝트, 다양한 클라이언트 경험.

3.  **신뢰성 (Reliability)**
    *   정의: 통역사의 일관성, 약속 이행, 긍정적 관계 유지 능력, 그리고 부정적 피드백의 부재.
    *   평가 기준: 고객 평가, 내부 평가, 재지명/장기 관계 이력, 긍정적 피드백, 그리고 부정적 피드백의 부재를 종합적으로 평가.
    *   가점 요소: 장기적인 신뢰 관계, 컴플레인 없는 이력, 높은 고객/내부 평가 점수.

4.  **정확성 (Accuracy)**
    *   정의: 통역의 명료성, 전문 용어의 정확한 사용, 오류율, 현장 대응 능력.
    *   평가 기준: 통역의 명료성, 전문 용어의 정확한 사용, 오류율, 현장 대응 능력, 그리고 커뮤니랩 내부 검증 기록을 종합적으로 평가.
    *   가점 요소: IT/기술 분야의 전문 용어 정확도, 커뮤니랩의 '상' 등급 현장 검증 기록.

5.  **타깃업계 적합성 (Target Industry Fit)**
    *   정의: 프로젝트의 특정 산업 분야에 대한 통역사의 직접적인 경험과 깊이 있는 이해도.
    *   평가 기준: 프로젝트의 특정 산업 분야(예: 반도체/디스플레이/전자)에 대한 통역사의 직접적인 경험, 해당 산업 내 주요 클라이언트/프로젝트 참여 이력, 그리고 해당 산업에 대한 깊이 있는 이해도를 종합적으로 평가.
    *   가점 요소: 해당 산업 내 현업 근무 이력(예: ASML 엔지니어), 특정 산업 내 주요 기업과의 반복적인 프로젝트.

---
**출력 형식:**
반드시 JSON 객체로만 응답하세요.
```json
{
  "expertise_score": [0-100],
  "experience_score": [0-100],
  "reliability_score": [0-100],
  "accuracy_score": [0-100],
  "target_industry_fit_score": [0-100],
  "final_overall_score": [0-100]
}
```
"""
    return prompt

def _get_embedding_from_faiss(faiss_index, interpreter_id: str, interpreter_faiss_map: Dict[str, int]) -> Optional[np.ndarray]:
    """FAISS 인덱스에서 특정 통역사의 임베딩을 가져오는 헬퍼 함수"""
    faiss_id = interpreter_faiss_map.get(interpreter_id)
    if faiss_id is None:
        print(f"Error: FAISS ID not found for interpreter {interpreter_id}")
        return None
    
    # FAISS에서 임베딩을 직접 가져오는 기능은 FAISS API에 없음.
    # FAISS는 검색을 위한 인덱스이므로, 임베딩 자체는 별도의 저장소(예: PKL 파일, DB)에서 가져와야 함.
    # 여기서는 임시로 FAISS ID를 사용하여 임베딩을 "가져오는" 것으로 가정.
    # 실제 구현에서는 interpreter_faiss_map을 통해 임베딩 벡터를 직접 조회해야 함.
    # 현재 interpreter_faiss_map은 Talent_ID -> FAISS ID 매핑만 가지고 있으므로,
    # FAISS ID -> Embedding Vector 매핑이 필요함.
    # 여기서는 임시로 랜덤 벡터를 반환.
    print(f"--- Mock Get Embedding from FAISS for {interpreter_id} (FAISS ID: {faiss_id}) ---")
    return np.random.rand(768) # 임의의 벡터 반환

def calculate_cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """두 벡터 간의 코사인 유사도를 계산하는 헬퍼 함수"""
    if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
        return 0.0
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

# --- 메인 랭킹 함수 (수정) ---
def filter_and_rank_interpreters(
    project_data: Dict[str, Any],
    all_interpreters_data: List[Dict[str, Any]], # 이미 통합된 데이터 (interpreters.csv + interpreter_chunks.csv)
    faiss_index, # FAISS 인덱스 객체
    embedding_model, # 임베딩 모델 객체 (OllamaEmbeddings)
    llm_client # LLM API 클라이언트 객체 (예: MockLLMClient)
) -> List[Dict[str, Any]]:
    """
    프로젝트 요구사항에 따라 통역사를 필터링하고 랭킹을 매깁니다.
    """
    project_language = project_data.get('project_language', 'N/A')
    industry_sectors = project_data.get('industry_sectors', [])
    required_experience_str = project_data.get('required_experience', 'N/A')
    interpretation_type = project_data.get('interpretation_type', 'N/A')
    project_description = project_data.get('project_description', 'N/A')
    priorities = project_data.get('priorities', [])

    # --- 1. 통역사 데이터 통합 및 1차 필터링 (Python) ---
    filtered_interpreters = []
    for interpreter_profile in all_interpreters_data:
        # 1.1. 결측치 처리 (0점으로 간주) - 이미 데이터 준비 단계에서 처리되었다고 가정
        # if 'average_client_rating' not in interpreter_profile or interpreter_profile['average_client_rating'] is None:
        #     interpreter_profile['average_client_rating'] = 0
        # ...

        # 1.2. 언어 필터링
        if project_language != 'N/A' and project_language not in interpreter_profile.get('languag', ''):
            continue

        # 1.3. 산업 분야 필터링 (넓은 범위)
        interpreter_specializations = interpreter_profile.get('primary_specializations', '').split(',')
        if industry_sectors and not any(sector.strip() in interpreter_specializations for sector in industry_sectors):
            continue
        
        # 1.4. 경력 필터링
        if required_experience_str != 'N/A':
            if not _meets_experience_criteria(interpreter_profile, required_experience_str):
                continue

        # 1.5. 통역 종류 필터링 (프로필 텍스트에서 확인)
        # 이 부분은 _get_relevant_text_chunks에서 통역 종류 관련 청크를 포함하도록 하고,
        # LLM이 평가하도록 하거나, 여기서 직접 키워드 매칭으로 필터링 가능
        # 현재는 LLM이 평가하도록 넘김
        
        filtered_interpreters.append(interpreter_profile)

    if not filtered_interpreters:
        print("1차 필터링 후 통역사가 없습니다.")
        return []

    # --- 2. LLM 기반 속성 점수 산출 (LLM 호출) ---
    interpreters_with_llm_scores = []
    for interpreter in filtered_interpreters:
        # 2.1. LLM 프롬프트 구성
        llm_prompt = _construct_llm_prompt(project_data, interpreter)
        
        # 2.2. LLM 호출
        try:
            llm_response_str = llm_client.invoke(llm_prompt)
            llm_attribute_scores = json.loads(llm_response_str)
        except Exception as e:
            print(f"LLM 호출 또는 파싱 오류 for {interpreter.get('name', 'Unknown')}: {e}")
            llm_attribute_scores = { # 오류 시 기본 점수 또는 0점 처리
                "expertise_score": 0, "experience_score": 0, "reliability_score": 0,
                "accuracy_score": 0, "target_industry_fit_score": 0, "final_overall_score": 0
            }
        
        interpreter['llm_attribute_scores'] = llm_attribute_scores
        interpreters_with_llm_scores.append(interpreter)

    # --- 3. 콘텐츠 기반 유사도 점수 산출 (Python) ---
    # 3.1. 프로젝트 쿼리 임베딩
    project_query_embedding_vec = embedding_model.embed_query(project_description)
    
    # 3.2. FAISS 인덱스 검색 (통역 경력 임베딩)
    # FAISS 인덱스에는 각 통역사의 경력 임베딩이 저장되어 있고, 해당 임베딩의 ID와 통역사 ID가 매핑되어 있어야 함
    # interpreter_faiss_map은 Talent_ID -> FAISS ID 매핑을 가지고 있다고 가정
    
    interpreters_with_all_scores = []
    for interpreter in interpreters_with_llm_scores:
        talent_id = interpreter.get('Talent_ID') # Talent_ID 컬럼 사용
        
        # FAISS에서 해당 통역사의 경력 임베딩 벡터를 가져옴
        interpreter_experience_embedding_vec = _get_embedding_from_faiss(faiss_index, talent_id, interpreter_faiss_map)
        
        similarity_score = 0.0
        if interpreter_experience_embedding_vec is not None:
            similarity_score = calculate_cosine_similarity(project_query_embedding_vec, interpreter_experience_embedding_vec)
        
        interpreter['content_similarity_score'] = similarity_score # 0-1 스케일
        interpreters_with_all_scores.append(interpreter)

    # --- 4. 최종 점수 계산, 정규화 및 랭킹 (Python) ---
    ranked_interpreters_raw = []
    
    # 4.1. 동적 가중치 설정 (예시 값)
    # 이 weight_map은 LLM 프롬프트의 가이드라인과 일치해야 함
    weight_map = {
        "전문성": {"1순위": 3, "2순위": 2.5, "3순위": 2, "4순위": 1.5, "5순위": 1.2, "기본": 1},
        "경력": {"1순위": 3, "2순위": 2.5, "3순위": 2, "4순위": 1.5, "5순위": 1.2, "기본": 1},
        "신뢰성": {"1순위": 3, "2순위": 2.5, "3순위": 2, "4순위": 1.5, "5순위": 1.2, "기본": 1},
        "정확성": {"1순위": 3, "2순위": 2.5, "3순위": 2, "4순위": 1.5, "5순위": 1.2, "기본": 1},
        "타깃업계 적합성": {"1순위": 3, "2순위": 2.5, "3순위": 2, "4순위": 1.5, "5순위": 1.2, "기본": 1},
    }
    similarity_base_weight = 1.0 # 유사도 점수에 대한 기본 가중치

    for interpreter in interpreters_with_all_scores:
        raw_final_score = 0
        
        # 4.2. 속성 점수 합산 (동적 가중치 적용)
        for attr_korean, attr_english in [
            ("전문성", "expertise_score"), ("경력", "experience_score"),
            ("신뢰성", "reliability_score"), ("정확성", "accuracy_score"),
            ("타깃업계 적합성", "target_industry_fit_score")
        ]:
            attr_score = interpreter['llm_attribute_scores'].get(attr_english, 0)
            
            # 우선순위에 따른 가중치 찾기
            current_attr_weight = weight_map[attr_korean]["기본"]
            for rank_idx, priority_attr in enumerate(priorities):
                if priority_attr == attr_korean:
                    current_attr_weight = weight_map[attr_korean][f"{rank_idx+1}순위"]
                    break
            
            raw_final_score += current_attr_weight * attr_score
            
        # 4.3. 콘텐츠 유사도 점수 합산 (0-1 스케일 유사도를 0-100 스케일로 변환 후 합산)
        raw_final_score += similarity_base_weight * (interpreter['content_similarity_score'] * 100)

        interpreter['raw_final_score'] = raw_final_score
        ranked_interpreters_raw.append(interpreter)

    # 4.4. 최종 점수 정규화 (100점 만점)
    # 이론적 최대 점수를 계산하여 정규화하는 것이 더 정확하지만,
    # 여기서는 현재 필터링된 통역사들 중 최고 점수를 기준으로 정규화
    max_raw_score_among_filtered = 0
    if ranked_interpreters_raw: # 리스트가 비어있지 않은 경우에만 계산
        max_raw_score_among_filtered = max(inter['raw_final_score'] for inter in ranked_interpreters_raw)

    if max_raw_score_among_filtered > 0:
        for interpreter in ranked_interpreters_raw:
            interpreter['final_score'] = (interpreter['raw_final_score'] / max_raw_score_among_filtered) * 100
    else: # 모든 점수가 0인 경우
        for interpreter in ranked_interpreters_raw:
            interpreter['final_score'] = 0

    # 4.5. 랭킹
    ranked_interpreters_raw.sort(key=lambda x: x['final_score'], reverse=True)

    return ranked_interpreters_raw

# --- DB 연결 및 데이터 로딩 (기존 코드 유지) ---
# ... (get_db_connection, get_all_interpreters_from_db 함수) ...

# --- 서비스 시작 시 FAISS 및 임베딩 모델 로딩 (기존 코드 유지) ---
# load_faiss_index_and_model() # 이 함수는 전역 변수를 로드하므로, 서비스 시작 시 한 번만 호출

# --- 기존 filter_and_rank_interpreters 함수는 위 코드로 대체 ---
# --- 기존 generate_recommendation_report 함수는 위 filter_and_rank_interpreters를 호출하도록 수정 ---
# --- 기존 _generate_combined_html_report 등 보고서 생성 함수는 랭킹된 결과를 받아 HTML 생성 ---

class CompactLLMReportGenerator:
    """LLM 전용 컴팩트 보고서 생성기"""
    
    def __init__(self, region_name: str = 'us-east-1'):
        self.bedrock = boto3.client(
            service_name='bedrock-runtime',
            region_name=region_name
        )
        self.model_id = 'us.anthropic.claude-3-5-sonnet-20241022-v2:0'
        
    def _invoke_claude(self, prompt: str, max_tokens: int = 4000) -> str:
        try:
            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "top_p": 0.9
            })
            
            response = self.bedrock.invoke_model(
                body=body,
                modelId=self.model_id,
                accept='application/json',
                contentType='application/json'
            )
            
            response_body = json.loads(response.get('body').read())
            return response_body['content'][0]['text']
            
        except Exception as e:
            print(f"Bedrock 호출 오류: {e}")
            return "평가 생성 중 오류가 발생했습니다."
    
    def load_interpreter_data(self, interpreter_name: str) -> Optional[Dict[str, Any]]:
        """
        통역사 데이터 로드 (DB에서)
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            통역사 정보 딕셔너리 또는 None
        """
        all_interpreters = get_all_interpreters_from_db()
        interpreter_data = next((inter for inter in all_interpreters if inter['name'] == interpreter_name), None)
        
        if not interpreter_data:
            print(f"Error: Interpreter '{interpreter_name}' not found in the database.")
            return None

        # 이력서 데이터 로드 (이력서가 별도 파일로 관리된다고 가정)
        # TODO: 이력서 데이터도 DB에서 관리되도록 변경 필요
        resume_content = "이력서 정보 없음"
        # try:
        #     with open('resume.md', 'r', encoding='utf-8') as f:
        #         resume_content = f.read()
        # except FileNotFoundError:
        #     pass # resume.md not found, use default "이력서 정보 없음"
        
        # DB에서 가져온 데이터를 기반으로 필요한 필드 구성
        return {
            'name': interpreter_data.get('name'),
            'education': interpreter_data.get('education'),
            'graduation_year': interpreter_data.get('graduation_year'),
            'gender': interpreter_data.get('gender'),
            'specialties': interpreter_data.get('specialties', 'N/A'),
            'keywords': interpreter_data.get('keywords', 'N/A'),
            'client_feedback': interpreter_data.get('client_feedback', 'N/A'),
            'client_rating': interpreter_data.get('client_rating', '중'),
            'field_evaluation': interpreter_data.get('field_evaluation', 'N/A'),
            'field_rating': interpreter_data.get('field_rating', '중'),
            'project_history': interpreter_data.get('project_history', 'N/A'),
            'teaching_experience': interpreter_data.get('teaching_experience', 'N/A'),
            'primary_specializations': interpreter_data.get('primary_specializations', 'N/A'),
            'languages': interpreter_data.get('languages', 'N/A'),
            'resume': resume_content[:2000] # Placeholder for resume, assuming it's not in DB yet
        }
    
    def generate_llm_report(self, interpreter_name: str, is_primary: bool = True) -> Dict[str, Any]:
        # 데이터 로드
        data = self.load_interpreter_data(interpreter_name)
        
        # 종합 평가 프롬프트 (수정하여 순위 정보 추가)
        comprehensive_prompt = f"""
당신은 통역사 평가 전문가입니다. 다음 정보를 바탕으로 {interpreter_name} 통역사에 대한 완전한 평가 보고서를 작성해주세요.
이 통역사는 {'1순위' if is_primary else '2순위'} 추천 인력으로 평가됩니다.

중요한 형식 지시사항: 
1. 절대로 마크다운 형식(#, ##, ###)을 사용하지 마세요.
2. 섹션 제목은 반드시 "1. 전문성 (Expertise) 분석:" 형태로만 표기하고 그 뒤에 바로 내용이 이어지도록 하세요.
3. 각 섹션 사이에는 빈 줄을 하나만 넣으세요.
4. **반드시 간접화법으로 작성하세요. 직접 인용이나 따옴표를 최소화하고, 정보를 요약하여 간결하게 전달하는 방식으로 작성하세요.**
5. 통역사의 정보를 요약하여 압축적으로 표현하는 간결한 문장을 사용하세요.
6. 문장은 3줄 이내로 간결하게 작성하고, 불필요한 수식어를 제거하세요.

**통역사 정보:**
- 이름: {data['name']}
- 고객 평가: {data['client_rating']}
- 현장 평가: {data['field_rating']}
- 전문 분야: {data['specialties']}
- 주요 키워드: {data['keywords']}
- 고객 피드백: {data['client_feedback']}
- 현장 평가 의견: {data['field_evaluation']}
- 평가 순위: {'1순위 추천 인력' if is_primary else '2순위 추천 인력'}

**이력서 정보:**
{data['resume']}

**프로젝트 요구사항:**
- 프로젝트: 노바티스 알츠하이머 신약 출시 기자회견
- 클라이언트: 노바티스 코리아
- 필요 전문성: 의료/제약 분야, 동시통역, 기자회견 경험
- 예상 기간: 2025년 9-10월

**작성 요청사항:**

다음은 섹션별 제목과 내용 양식입니다. 각 제목 뒤에는 별다른 마크다운이나 번호 없이 내용이 바로 이어져야 합니다:

전문성 (Expertise) 분석: (200-250자) 대표 현장평 및 고객사 피드백에서 드러난 주제/용어 이해 수준을 기반으로 평가수준(상, 중, 하) 명시. 의료/제약 분야 주제 지시에 대한 전문성 수준 및 전문 용어 이해도 수준. 관련 경험과 지식 평가. 프로젝트 요구사항과의 부합도.

정확성 (Accuracy) 분석: (200-250자) 대표 현장평의 통역 핵심 역량 및 전달력에 대한 서술을 종합하여 평가수준(상, 중, 하) 명시. 의료/제약 분야 관련 의미 전달 충실도 및 발화 명료성 평가. 프로젝트 요구사항과의 부합도.

경력 (Experience) 분석: (200-250자) 등록된 프로젝트 이력의 양과 질을 바탕으로 평가수준(상, 중, 하) 명시. 주요 프로젝트 수행 경험.

신뢰성 (Reliability) 분석: (200-250자) 대표 현장평의 사전 준비성, 전문가 태도, 시간 준수 여부 등을 종합하여 평가수준(상, 중, 하) 명시. 협업 태도, 일정 준수 능력 평가.

타깃업계평가 (Target Industry Fit): (200-250자) 클라이언트의 산업 분야와 동일한 과거 프로젝트의 '고객사 평가' 데이터를 필터링하여 평가수준(상, 중, 하) 명시. 동종업계 이전 클라이언트의 피드백.

추천 의견: (150-200자) 명확한 추천 수준 (적극추천/추천/조건부추천/비추천). 추천 근거 또는 조건 제시. 프로젝트 성공 가능성 평가. {'1순위' if is_primary else '2순위'} 추천 이유.

종합 평가: (300-400자) 통역사의 전반적인 역량과 프로젝트 적합성 평가. 강점과 개선점을 균형있게 제시. 구체적이고 객관적인 분석.

점수 평가: (아래 각 항목에 대해 반드시 0-100 사이의 구체적인 점수를 숫자로만 입력)
전문성 (Expertise): _점
정확성 (Accuracy): _점
경력 (Experience): _점
신뢰성 (Reliability): _점
타깃업계평가 (Target Industry Fit): _점
종합 점수: _점

마지막으로 한 번 더 강조합니다: 어떠한 마크다운 형식(#, ##)도 사용하지 마세요. 섹션 제목은 단순 텍스트로만 작성하고 그 뒤에 내용이 바로 이어지게 해주세요.
"""
        llm_response = self._invoke_claude(comprehensive_prompt, max_tokens=6000)

        # 개요 요약 프롬프트 추가
        summary_prompt = f"""
다음 통역사 정보를 바탕으로 노바티스 알츠하이머 신약 출시 기자회견을 위한 간결한 개요 문장 3줄만 작성해주세요.
아래 양식을 반드시 지켜주세요:

1. 본 보고서는 노바티스 알츠하이머 신약 출시 기자회견의 성공적인 수행을 위해 최고 수준의 통역사를 제안하는 것을 목적으로 합니다.
2. 추천 순위 {'1위' if is_primary else '2위'} {interpreter_name} 통역사를 {'1차' if is_primary else '2차'} 추천 인력으로 지정하였습니다.
3. 해당 전문가의 강점을 '상·중·하' 3단계 기준으로 평가하고 Radar Chart로 시각화했습니다.

이 세 문장만 작성해주세요.

**통역사 정보:**
- 이름: {data['name']}
- 고객 평가: {data['client_rating']}
- 현장 평가: {data['field_rating']}
- 전문 분야: {data['specialties']}
- 주요 키워드: {data['keywords']}
"""
    
        # 개요 요약 생성 (LLM 호출)
        llm_summary = self._invoke_claude(summary_prompt, max_tokens=500)
        
        # 결과 구성
        result = {
            'metadata': {
                'interpreter_name': interpreter_name,
                'generation_date': datetime.now().isoformat(),
                'model_id': self.model_id,
                'rank': 1 if is_primary else 2
            },
            'input_data': data,
            'llm_evaluation': llm_response,
            'llm_summary': llm_summary,
            'generation_time': datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')
        }
        
        return result
    
    def extract_scores_from_llm(self, llm_response: str) -> Dict[str, int]:
        """
        LLM 응답에서 점수 추출 
        
        Args:
            llm_response: LLM 응답 텍스트
            
        Returns:
            점수 딕셔너리
        """
        scores = {
            'technical_expertise': 70,
            'language_proficiency': 75, 
            'client_satisfaction': 80,
            'field_response': 75,
            'project_fit': 80,
            'overall_score': 75
        } # fallback 시 점수 하드코딩
        
        # LLM 응답에서 점수 패턴 찾기
        patterns = {
            'technical_expertise': r'전문성.*?(\d{1,3})점',
            'language_proficiency': r'정확성.*?(\d{1,3})점', 
            'client_satisfaction': r'경력.*?(\d{1,3})점',
            'field_response': r'신뢰성.*?(\d{1,3})점',
            'project_fit': r'타깃업계평가.*?(\d{1,3})점',
            'overall_score': r'종합.*?점수.*?(\d{1,3})점'
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, llm_response)
            if match:
                score = int(match.group(1))
                if 0 <= score <= 100:  # 유효한 점수 범위 확인
                    scores[key] = score
    
        return scores

    def save_to_html(self, primary_report_data: Dict[str, Any], secondary_report_data: Dict[str, Any], output_file: str) -> None:
        """
        두 개의 통역사 보고서를 HTML 파일로 저장 (레이더 차트 포함)
        
        Args:
            primary_report_data: 1순위 통역사 보고서 데이터
            secondary_report_data: 2순위 통역사 보고서 데이터
            output_file: 출력 파일명
        """
        primary_metadata = primary_report_data['metadata']
        secondary_metadata = secondary_report_data['metadata']
        
        # LLM 응답에서 점수 추출
        primary_scores = self.extract_scores_from_llm(primary_report_data['llm_evaluation'])
        secondary_scores = self.extract_scores_from_llm(secondary_report_data['llm_evaluation'])
        
        html_content = f"""<!DOCTYPE html>
<html lang=\"ko\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>핵심인력 추천 보고서: 역량비교 분석(MVP) - 순위별 추천</title>
    <script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
    <style>
        body {{
            font-family: 'Noto Sans KR', sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        .header {{
            text-align: center;
            border-bottom: 3px solid #01135d;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            color: #01135d;
            margin: 0;
            font-size: 2.2em;
        }}
        .header .subtitle {{
            color: #7f8c8d;
            font-size: 1.1em;
            margin-top: 10px;
        }}
        .llm-badge {{
            background: linear-gradient(135deg, #c59847 0%, #764ba2 100%);
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            display: inline-block;
            margin: 10px 0;
            font-weight: bold;
        }}
        .section {{
            margin-bottom: 30px;
        }}
        .section-title {{
            background: #34495e;
            color: white;
            padding: 10px 20px;
            margin: 20px 0 15px 0;
            border-radius: 5px;
            font-weight: bold;
            font-size: 1.2em;
        }}
        .primary-section {{
            background: #01135D;
        }}
        .secondary-section {{
            background: #2c3e50;
        }}
        .chart-container {{
            display: flex;
            justify-content: space-around;
            align-items: flex-start;
            flex-wrap: wrap;
            gap: 30px;
            margin: 30px 0;
        }}
        .chart-wrapper {{
            flex: 1;
            min-width: 400px;
            max-width: 500px;
        }}
        .chart-title {{
            text-align: center;
            font-weight: bold;
            color: #01135d;
            margin-bottom: 15px;
            font-size: 1.1em;
        }}
        .llm-content {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #01135D;
            margin: 15px 0;
            white-space: pre-line;
            font-size: 1.1em;
            line-height: 1.6;
        }}
        .evaluation-section {{
            margin-bottom: 30px;
        }}
        .evaluation-title {{
            font-weight: bold;
            color: #01135D;
            margin-bottom: 10px;
        }}
        .footer {{
            text-align: center;
            color: #7f8c8d;
            font-size: 0.9em;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
        }}
        .recommendation-header {{
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 20px;
        }}
        .rank-badge {{
            display: inline-block;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background-color: #01135D;
            color: white;
            text-align: center;
            line-height: 40px;
            font-weight: bold;
            font-size: 1.2em;
        }}
        .rank-badge.secondary {{
            background-color: #2c3e50;
        }}
        .recommendation-title {{
            margin: 0;
            font-size: 1.8em;
            color: #01135D;
        }}
        .recommendation-title.secondary {{
            color: #2c3e50;
        }}
        .toggle-button {{
            background-color: #01135D;
            color: white;
            border: none;
            padding: 8px 16px;
            margin: 10px 0;
            border-radius: 5px;
            cursor: pointer;
            font-weight: bold;
            display: block;
            width: 100%;
        }}
        .toggle-button.secondary {{
            background-color: #2c3e50;
        }}
        .comparison-chart-container {{
            margin: 30px 0;
        }}
        @media (max-width: 768px) {{
            .chart-container {{
                flex-direction: column;
            }}
            .chart-wrapper {{
                min-width: 300px;
            }}
        }}
        .score-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        .score-table th, .score-table td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: left;
        }}
        .score-table th {{
            background-color: #f8f9fa;
            font-weight: bold;
        }}
        .score-cell {{
            font-weight: bold;
            color: #01135D;
        }}
        .flex-container {{
            display: flex;
            justify-content: space-between;
            align-items: stretch;
            gap: 30px;
            margin: 30px 0;
        }}
        .chart-section {{
            flex: 1;
            max-width: 500px;
            display: flex;          /* 추가 */
            flex-direction: column; /* 추가 */
        }}
        .scores-section {{
            flex: 1;
            max-width: 500px;
        }}
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <h1>핵심인력 추천 보고서: 역량비교 분석(MVP)</h1>
            <div class=\"subtitle\">노바티스 알츠하이머 신약 출시 기자회견 - {primary_report_data['generation_time']}</div>           
        </div>

        <!-- 1. 개요 섹션 -->
        <div class=\"section\">
            <div class=\"section-title\">개요</div>
            <div class=\"llm-content\">{primary_report_data['llm_summary']}</div>
        </div>

        <!-- 2. 통역사 역량 비교 분석 차트 -->
        <div class=\"comparison-chart-container\">
            <div class=\"section-title\">통역사 역량 비교 분석</div>
            <canvas id=\"comparisonChart\" width=\"800\" height=\"300\"></canvas>
        </div>

        <!-- 3. 1순위 통역사 평가 -->
        <div class=\"section\">
            <div class=\"recommendation-header\">
                <span class=\"rank-badge\">1</span>
                <h2 class=\"recommendation-title\">{primary_metadata['interpreter_name']} 평가</h2>
            </div>
            <!-- AI 종합 평가 -->
            <div class=\"section-title primary-section\">AI 종합 평가</div>
            <div class=\"llm-content\">{primary_report_data['llm_evaluation']}</div>
        
            <!-- 1순위 통역사의 레이더 차트 및 점수 평가 -->
            <div class=\"flex-container\">
                <div class=\"chart-section\">
                    <div class=\"chart-title\">{primary_metadata['interpreter_name']} 전문 역량 평가</div>
                    <canvas id=\"primarySkillsRadarChart\" width=\"400\" height=\"400\"></canvas>
                </div>
                <div class=\"scores-section\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr>
                            <th>평가 항목</th>
                            <th>점수</th>
                        </tr>
                        <tr>
                            <td>전문성 (Expertise)</td>
                            <td class=\"score-cell\">{primary_scores['technical_expertise']}</td>
                        </tr>
                        <tr>
                            <td>정확성 (Accuracy)</td>
                            <td class=\"score-cell\">{primary_scores['language_proficiency']}</td>
                        </tr>
                        <tr>
                            <td>경력 (Experience)</td>
                            <td class=\"score-cell\">{primary_scores['client_satisfaction']}</td>
                        </tr>
                        <tr>
                            <td>신뢰성 (Reliability)</td>
                            <td class=\"score-cell\">{primary_scores['field_response']}</td>
                        </tr>
                        <tr>
                            <td>타깃업계평가 (Target Industry Fit)</td>
                            <td class=\"score-cell\">{primary_scores['project_fit']}</td>
                        </tr>
                        <tr>
                            <td><strong>종합 점수</strong></td>
                            <td class=\"score-cell\"><strong>{primary_scores['overall_score']}</strong></td>
                        </tr>
                    </table>
                </div>
            </div>
        </div>

        <!-- 4. 2순위 통역사 평가 -->
        <div class=\"section\">
            <div class=\"recommendation-header\">
                <span class=\"rank-badge secondary\">2</span>
                <h2 class=\"recommendation-title secondary\">{secondary_metadata['interpreter_name']} 평가</h2>
            </div>
            <!-- AI 종합 평가 -->
            <div class=\"section-title secondary-section\">AI 종합 평가</div>
            <div class=\"llm-content\">{secondary_report_data['llm_evaluation']}</div>
        
            <!-- 레이더 차트 및 점수 평가 -->
            <!-- 2순위 통역사의 레이더 차트 및 점수 평가 -->
<div class=\"flex-container\">
    <div class=\"chart-section\">
        <div class=\"chart-title\">{secondary_metadata['interpreter_name']} 전문 역량 평가</div>
        <canvas id=\"secondarySkillsRadarChart\" width=\"400\" height=\"400\"></canvas>
    </div>
    <div class=\"scores-section\">
        <div class=\"chart-title\">점수 평가</div>
        <table class=\"score-table\">
            <tr>
                <th>평가 항목</th>
                <th>점수</th>
            </tr>
            <tr>
                <td>전문성 (Expertise)</td>
                <td class=\"score-cell\">{secondary_scores['technical_expertise']}</td>
            </tr>
            <tr>
                <td>정확성 (Accuracy)</td>
                <td class=\"score-cell\">{secondary_scores['language_proficiency']}</td>
            </tr>
            <tr>
                <td>경력 (Experience)</td>
                <td class=\"score-cell\">{secondary_scores['client_satisfaction']}</td>
            </tr>
            <tr>
                <td>신뢰성 (Reliability)</td>
                <td class=\"score-cell\">{secondary_scores['field_response']}</td>
            </tr>
            <tr>
                <td>타깃업계평가 (Target Industry Fit)</td>
                <td class=\"score-cell\">{secondary_scores['project_fit']}</td>
            </tr>
            <tr>
                <td><strong>종합 점수</strong></td>
                <td class=\"score-cell\"><strong>{secondary_scores['overall_score']}</strong></td>
            </tr>
        </table>
    </div>
</div>
        </div>

        <div class=\"footer\">
            <p>이 보고서는 AWS Bedrock Claude Sonnet 3.5을 활용하여 완전 자동 생성되었습니다.<br>
            생성 일시: {primary_report_data['generation_time']} | 모델: {primary_metadata['model_id']}</p>
        </div>
    </div>

    <script>
        // 1순위 통역사 역량 레이더 차트
        const primarySkillsCtx = document.getElementById('primarySkillsRadarChart').getContext('2d');
        const primarySkillsChart = new Chart(primarySkillsCtx, {{
            type: 'radar',
            data: {{
                labels: ['전문성 (Expertise)', '정확성 (Accuracy)', '경력 (Experience)', '신뢰성 (Reliability)', '타깃업계평가 (Target Industry Fit)'],
                datasets: [{{
                    label: '{primary_metadata['interpreter_name']} (AI 평가)',
                    data: [{primary_scores['technical_expertise']}, {primary_scores['language_proficiency']}, {primary_scores['client_satisfaction']}, {primary_scores['field_response']}, {primary_scores['project_fit']}],
                    backgroundColor: 'rgba(102, 126, 234, 0.2)',
                    borderColor: 'rgba(102, 126, 234, 1)',
                    borderWidth: 2,
                    pointBackgroundColor: 'rgba(102, 126, 234, 1)',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: 'rgba(102, 126, 234, 1)'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{
                            stepSize: 20
                        }}
                    }}
                }},
                plugins: {{
                    legend: {{
                        position: 'top'
                    }}
                }}
            }}
        }});
        
        // 2순위 통역사 역량 레이더 차트
        const secondarySkillsCtx = document.getElementById('secondarySkillsRadarChart').getContext('2d');
        const secondarySkillsChart = new Chart(secondarySkillsCtx, {{
            type: 'radar',
            data: {{
                labels: ['전문성 (Expertise)', '정확성 (Accuracy)', '경력 (Experience)', '신뢰성 (Reliability)', '타깃업계평가 (Target Industry Fit)'],
                datasets: [{{
                    label: '{secondary_metadata['interpreter_name']} (AI 평가)',
                    data: [{secondary_scores['technical_expertise']}, {secondary_scores['language_proficiency']}, {secondary_scores['client_satisfaction']}, {secondary_scores['field_response']}, {secondary_scores['project_fit']}],
                    backgroundColor: 'rgba(244, 186, 26, 0.3)',  // F4BA1A with opacity
                    borderColor: '#F4BA1A',       // F4BA1A solid
                    borderWidth: 2,
                    pointBackgroundColor: '#F4BA1A',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: '#F4BA1A'
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{
                            stepSize: 20
                        }}
                    }}
                }},
                plugins: {{
                    legend: {{
                        position: 'top'
                    }}
                }}
            }}
        }});

        // 통역사 역량 비교 차트
        const comparisonCtx = document.getElementById('comparisonChart').getContext('2d');
        const comparisonChart = new Chart(comparisonCtx, {{
            type: 'bar',
            data: {{
                labels: ['전문성 (Expertise)', '정확성 (Accuracy)', '경력 (Experience)', '신뢰성 (Reliability)', '타깃업계평가 (Target Industry Fit)', '종합 점수'],
                datasets: [
                    {{
                        label: '{primary_metadata['interpreter_name']} (1순위)',
                        data: [
                            {primary_scores['technical_expertise']}, 
                            {primary_scores['language_proficiency']}, 
                            {primary_scores['client_satisfaction']}, 
                            {primary_scores['field_response']}, 
                            {primary_scores['project_fit']}, 
                            {primary_scores['overall_score']}
                        ],
                        backgroundColor: '#5584FF',
                        borderColor: '#5584FF',
                        borderWidth: 1
                    }},
                    {{
                        label: '{secondary_metadata['interpreter_name']} (2순위)',
                        data: [
                            {secondary_scores['technical_expertise']}, 
                            {secondary_scores['language_proficiency']}, 
                            {secondary_scores['client_satisfaction']}, 
                            {secondary_scores['field_response']}, 
                            {secondary_scores['project_fit']}, 
                            {secondary_scores['overall_score']}
                        ],
                        backgroundColor: '#F4BA1A',
                        borderColor: '#F4BA1A',
                        borderWidth: 1
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                scales: {{
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{
                            stepSize: 20
                        }}
                    }}
                }},
                plugins: {{
                    legend: {{
                        position: 'top'
                    }},
                    title: {{
                        display: true,
                        text: '1순위 vs 2순위 통역사 역량 비교'
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def save_to_markdown(self, primary_report_data: Dict[str, Any], secondary_report_data: Dict[str, Any], output_file: str) -> None:
        """
        두 개의 통역사 보고서를 마크다운 파일로 저장
        
        Args:
            primary_report_data: 1순위 통역사 보고서 데이터
            secondary_report_data: 2순위 통역사 보고서 데이터
            output_file: 출력 파일명
        """
        primary_metadata = primary_report_data['metadata']
        secondary_metadata = secondary_report_data['metadata']
        
        markdown_content = f"""# 통역사 LLM 평가 순위 보고서

**생성일시**: {primary_report_data['generation_time']}  
**모델**: {primary_metadata['model_id']}

---

## 개요

{primary_report_data['llm_summary']}

---

## 1순위 추천: {primary_metadata['interpreter_name']}

### AI 종합 평가

{primary_report_data['llm_evaluation']}

---

## 2순위 추천: {secondary_metadata['interpreter_name']}

### AI 종합 평가

{secondary_report_data['llm_evaluation']}

---

## 평가 메타데이터

- **평가 방식**: LLM 전용 통합 평가
- **생성 일시**: {primary_report_data['generation_time']}
- **AI 모델**: Bedrock Claude Sonnet 3.5

> 이 보고서는 AWS Bedrock Claude Sonnet 3.5을 활용하여 완전 자동 생성된 AI 평가입니다.
"""

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
    
    def generate_recommendation_report(
        self,
        project_language: str,
        industry_sectors: List[str],
        required_personnel_count: int,
        project_description: str,
        output_format: str = 'html'
    ) -> str:
        """
        프로젝트 요구사항에 따라 통역사를 필터링, 순위화하고 추천 보고서를 생성합니다.

        Args:
            project_language: 프로젝트 언어 쌍.
            industry_sectors: 프로젝트 산업 분야 리스트 (최대 3개).
            required_personnel_count: 필요한 통역사 수.
            project_description: 프로젝트 상세 설명 (임베딩용).
            output_format: 출력 형식 ('html' 또는 'markdown').

        Returns:
            생성된 보고서 내용 (HTML 또는 Markdown 문자열).
        """
        print("통역사 필터링 및 순위화 시작...")
        ranked_interpreters = filter_and_rank_interpreters(
            project_language,
            industry_sectors,
            required_personnel_count,
            project_description
        )

        if not ranked_interpreters:
            return "<!-- No interpreters found for the given criteria. -->"

        print(f"총 {len(ranked_interpreters)}명의 통역사 추천 보고서 생성 시작...")
        
        all_reports = []
        for i, interpreter_data in enumerate(ranked_interpreters):
            interpreter_name = interpreter_data['name']
            is_primary = (i == 0) # First interpreter is primary
            report = self.generate_llm_report(interpreter_name, is_primary=is_primary)
            all_reports.append(report)

        # Now, adapt save_to_html/markdown to handle multiple reports
        if output_format == 'html':
            return self._generate_combined_html_report(all_reports, project_description)
        elif output_format == 'markdown':
            return self._generate_combined_markdown_report(all_reports, project_description)
        else:
            return "Invalid output format specified."

    def _generate_combined_html_report(self, reports: List[Dict[str, Any]], project_description: str) -> str:
        """
        여러 통역사 보고서를 하나의 HTML 파일로 통합합니다.
        """
        color_palette = [
            ("rgba(85, 132, 255, 0.22)", "#5584FF"),
            ("rgba(244, 186, 26, 0.28)", "#F4BA1A"),
            ("rgba(34, 197, 94, 0.25)", "#22C55E"),
        ]

        combined_datasets_js: List[str] = []
        for idx, report_data in enumerate(reports[:2]):
            metadata = report_data['metadata']
            scores = self.extract_scores_from_llm(report_data['llm_evaluation'])
            bg_color, border_color = color_palette[idx % len(color_palette)]
            rank_value = metadata.get('rank', idx + 1)
            rank_label = f"{rank_value}순위" if isinstance(rank_value, int) else str(rank_value)
            dataset_js = (
                f"{{\n"
                f"            label: '{metadata['interpreter_name']} ({rank_label})',\n"
                f"            data: [{scores['technical_expertise']}, {scores['language_proficiency']}, {scores['client_satisfaction']}, {scores['field_response']}, {scores['project_fit']}],\n"
                f"            backgroundColor: '{bg_color}',\n"
                f"            borderColor: '{border_color}',\n"
                f"            borderWidth: 2,\n"
                f"            pointBackgroundColor: '{border_color}',\n"
                f"            pointBorderColor: '#fff',\n"
                f"            pointHoverBackgroundColor: '#fff',\n"
                f"            pointHoverBorderColor: '{border_color}'\n"
                f"        }}"
            )
            combined_datasets_js.append(dataset_js)

        html_parts = []
        # Header
        html_parts.append(f"""<!DOCTYPE html>
<html lang=\"ko\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>핵심인력 추천 보고서</title>
    <script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
    <style>
        body {{ font-family: 'Noto Sans KR', sans-serif; line-height: 1.6; margin: 0; padding: 20px; background-color: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        .header {{ text-align: center; border-bottom: 3px solid #01135d; padding-bottom: 20px; margin-bottom: 30px; }}
        .header h1 {{ color: #01135d; margin: 0; font-size: 2.2em; }}
        .header .subtitle {{ color: #7f8c8d; font-size: 1.1em; margin-top: 10px; }}
        .section {{ margin-bottom: 30px; }}
        .combined-chart-container {{ margin: 30px 0; display: flex; justify-content: center; }}
        .section-title {{ background: #34495e; color: white; padding: 10px 20px; margin: 20px 0 15px 0; border-radius: 5px; font-weight: bold; font-size: 1.2em; }}
        .llm-content {{ background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #01135D; margin: 15px 0; white-space: pre-line; font-size: 1.1em; line-height: 1.6; }}
        .recommendation-header {{ display: flex; align-items: center; gap: 15px; margin-bottom: 20px; }}
        .rank-badge {{ display: inline-block; width: 40px; height: 40px; border-radius: 50%; background-color: #01135D; color: white; text-align: center; line-height: 40px; font-weight: bold; font-size: 1.2em; }}
        .recommendation-title {{ margin: 0; font-size: 1.8em; color: #01135D; }}
        .score-table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        .score-table th, .score-table td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        .score-table th {{ background-color: #f8f9fa; font-weight: bold; }}
        .score-cell {{ font-weight: bold; color: #01135D; }}
        .flex-container {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 30px; margin: 30px 0; flex-wrap: wrap; }}
        .chart-section {{ flex: 1; max-width: 500px; display: flex; flex-direction: column; align-items: center; gap: 16px; }}
        .scores-section {{ flex: 1; max-width: 500px; }}
        .radar-wrapper {{ position: relative; width: min(100%, 360px); height: 360px; overflow: hidden; margin: 0 auto; }}
        .radar-wrapper canvas {{ position: absolute; inset: 0; width: 100% !important; height: 100% !important; }}
        .footer {{ text-align: center; color: #7f8c8d; font-size: 0.9em; margin-top: 40px; padding-top: 20px; border-top: 1px solid #ecf0f1; }}
    </style>
</head>
<body>
    <div class=\"container\">
        <div class=\"header\">
            <h1>핵심인력 추천 보고서</h1>
            <div class=\"subtitle\">프로젝트: {project_description} - {datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')}</div>           
        </div>
        <div class=\"section\"><div class=\"section-title\">개요</div><div class=\"llm-content\">본 보고서는 프로젝트 요구사항에 따라 최적의 통역사를 추천합니다.</div></div>
""")

        if combined_datasets_js:
            html_parts.append("""
        <div class=\"section\">
            <div class=\"section-title\">통역사 통합 역량 비교</div>
            <div class=\"combined-chart-container\">
                <div class=\"radar-wrapper\">
                    <canvas id=\"combinedRadarChart\" width=\"520\" height=\"520\"></canvas>
                </div>
            </div>
        </div>
""")

        for i, report_data in enumerate(reports):
            metadata = report_data['metadata']
            scores = self.extract_scores_from_llm(report_data['llm_evaluation'])
            rank_color = "#01135D" if i == 0 else "#2c3e50" # Primary vs Secondary color
            
            html_parts.append(f"""
        <div class=\"section\">
            <div class=\"recommendation-header\">
                <span class=\"rank-badge\" style=\"background-color: {rank_color};\">{i+1}</span>
                <h2 class=\"recommendation-title\" style=\"color: {rank_color};\">{metadata['interpreter_name']} 평가</h2>
            </div>
            <div class=\"section-title\" style=\"background-color: {rank_color};\">AI 종합 평가</div>
            <div class=\"llm-content\">{report_data['llm_evaluation']}</div>
        
            <div class=\"flex-container\">
                <div class=\"chart-section\">
                    <div class=\"chart-title\">{metadata['interpreter_name']} 전문 역량 평가</div>
                    <div class=\"radar-wrapper\">
                        <canvas id=\"skillsRadarChart_{i}\" width=\"360\" height=\"360\"></canvas>
                    </div>
                </div>
                <div class=\"scores-section\">
                    <div class=\"chart-title\">점수 평가</div>
                    <table class=\"score-table\">
                        <tr><th>평가 항목</th><th>점수</th></tr>
                        <tr><td>전문성 (Expertise)</td><td class=\"score-cell\">{scores['technical_expertise']}</td></tr>
                        <tr><td>정확성 (Accuracy)</td><td class=\"score-cell\">{scores['language_proficiency']}</td></tr>
                        <tr><td>경력 (Experience)</td><td class=\"score-cell\">{scores['client_satisfaction']}</td></tr>
                        <tr><td>신뢰성 (Reliability)</td><td class=\"score-cell\">{scores['field_response']}</td></tr>
                        <tr><td>타깃업계평가 (Target Industry Fit)</td><td class=\"score-cell\">{scores['project_fit']}</td></tr>
                        <tr><td><strong>종합 점수</strong></td><td class=\"score-cell\"><strong>{scores['overall_score']}</strong></td></tr>
                    </table>
                </div>
            </div>
        </div>
""")
        # Radar Chart Scripts
        html_parts.append("<script>")

        if combined_datasets_js:
            combined_datasets_literal = ",\n                ".join(combined_datasets_js)
            html_parts.append(f"""
        const combinedRadarCtx = document.getElementById('combinedRadarChart').getContext('2d');
        new Chart(combinedRadarCtx, {{
            type: 'radar',
            data: {{
                labels: ['전문성 (Expertise)', '정확성 (Accuracy)', '경력 (Experience)', '신뢰성 (Reliability)', '타깃업계평가 (Target Industry Fit)'],
                datasets: [
                    {combined_datasets_literal}
                ]
            }},
            options: {{
                responsive: false,
                maintainAspectRatio: false,
                scales: {{
                    r: {{
                        beginAtZero: true,
                        max: 100,
                        ticks: {{ stepSize: 20 }}
                    }}
                }},
                plugins: {{
                    legend: {{ position: 'top' }}
                }}
            }}
        }});
""")

        for i, report_data in enumerate(reports):
            metadata = report_data['metadata']
            scores = self.extract_scores_from_llm(report_data['llm_evaluation'])
            html_parts.append(f"""
        const skillsCtx_{i} = document.getElementById('skillsRadarChart_{i}').getContext('2d');
        new Chart(skillsCtx_{i}, {{
            type: 'radar',
            data: {{
                labels: ['전문성 (Expertise)', '정확성 (Accuracy)', '경력 (Experience)', '신뢰성 (Reliability)', '타깃업계평가 (Target Industry Fit)'],
                datasets: [{{
                    label: '{metadata['interpreter_name']} (AI 평가)',
                    data: [{scores['technical_expertise']}, {scores['language_proficiency']}, {scores['client_satisfaction']}, {scores['field_response']}, {scores['project_fit']}],
                    backgroundColor: 'rgba(102, 126, 234, 0.2)',
                    borderColor: 'rgba(102, 126, 234, 1)',
                    borderWidth: 2,
                    pointBackgroundColor: 'rgba(102, 126, 234, 1)',
                    pointBorderColor: '#fff',
                    pointHoverBackgroundColor: '#fff',
                    pointHoverBorderColor: 'rgba(102, 126, 234, 1)'
                }}]
            }},
            options: {{
                responsive: false,
                maintainAspectRatio: false,
                scales: {{ r: {{ beginAtZero: true, max: 100, ticks: {{ stepSize: 20 }} }} }},
                plugins: {{ legend: {{ position: 'top' }} }}
            }}
        }});
""")
        html_parts.append("</script>")

        # Footer
        html_parts.append(f"""
        <div class=\"footer\">
            <p>이 보고서는 AWS Bedrock Claude Sonnet 3.5을 활용하여 완전 자동 생성되었습니다.<br>
            생성 일시: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')} | 모델: {reports[0]['metadata']['model_id'] if reports else 'N/A'}</p>
        </div>
    </div>
</body>
</html>""")
        return "".join(html_parts)

    def _generate_combined_markdown_report(self, reports: List[Dict[str, Any]], project_description: str) -> str:
        """
        여러 통역사 보고서를 하나의 Markdown 문자열로 통합합니다.
        """
        markdown_parts = []
        markdown_parts.append(f"# 핵심인력 추천 보고서\n\n")
        markdown_parts.append(f"**프로젝트**: {project_description}\n")
        markdown_parts.append(f"**생성일시**: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')}\n")
        markdown_parts.append(f"**AI 모델**: {reports[0]['metadata']['model_id'] if reports else 'N/A'}\n\n---\n\n")
        
        markdown_parts.append("## 개요\n\n")
        markdown_parts.append("본 보고서는 프로젝트 요구사항에 따라 최적의 통역사를 추천합니다.\n\n---\n\n")

        for i, report_data in enumerate(reports):
            metadata = report_data['metadata']
            markdown_parts.append(f"## {i+1}순위 추천: {metadata['interpreter_name']}\n\n")
            markdown_parts.append(f"### AI 종합 평가\n\n{report_data['llm_evaluation']}\n\n---\n\n")
        
        markdown_parts.append(f"## 평가 메타데이터\n\n")
        markdown_parts.append(f"- **평가 방식**: LLM 전용 통합 평가\n")
        markdown_parts.append(f"- **생성 일시**: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')}\n")
        markdown_parts.append(f"- **AI 모델**: {reports[0]['metadata']['model_id'] if reports else 'N/A'}\n\n")
        markdown_parts.append(f"> 이 보고서는 AWS Bedrock Claude Sonnet 3.5을 활용하여 완전 자동 생성된 AI 평가입니다.\n")

        return "".join(markdown_parts)

    # Remove the old evaluate_and_rank_interpreters and generate_report_for_interpreter methods
    # as they are replaced by generate_recommendation_report and the external filter_and_rank_interpreters
    


import argparse

def main():
    parser = argparse.ArgumentParser(description="Generate interpreter recommendation report.")
    parser.add_argument("--project_language", type=str, required=True, help="The language pair required for the project (e.g., '한국어-영어').")
    parser.add_argument("--industry_sectors", type=str, required=True, help="Comma-separated list of industry sectors for the project.")
    parser.add_argument("--required_personnel_count", type=int, required=True, help="The number of interpreters required for the project.")
    parser.add_argument("--project_description", type=str, required=True, help="A detailed description of the project for embedding similarity.")
    parser.add_argument("--output_format", type=str, default="html", choices=["html", "markdown"], help="Output format for the report (html or markdown).")

    args = parser.parse_args()

    # Convert comma-separated industry sectors string to a list
    industry_sectors_list = [s.strip() for s in args.industry_sectors.split(',') if s.strip()]

    generator = CompactLLMReportGenerator()
    report_content = generator.generate_recommendation_report(
        project_language=args.project_language,
        industry_sectors=industry_sectors_list,
        required_personnel_count=args.required_personnel_count,
        project_description=args.project_description,
        output_format=args.output_format
    )
    print(report_content)

if __name__ == "__main__":
    main()
