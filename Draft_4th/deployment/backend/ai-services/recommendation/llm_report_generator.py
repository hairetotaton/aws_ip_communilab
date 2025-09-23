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
warnings.filterwarnings('ignore')

import faiss
from embedding import OllamaEmbeddings

# Load the FAISS index and model
# These should ideally be loaded once when the service starts
FAISS_INDEX_PATH = "faiss_ollama_index/index.faiss"
FAISS_PKL_PATH = "faiss_ollama_index/index.pkl"
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" # Example model

# Global variables to store the loaded index and model
faiss_index = None
embedding_model = None

def load_faiss_index_and_model():
    global faiss_index, embedding_model
    if faiss_index is None:
        faiss_index = faiss.read_index(FAISS_INDEX_PATH)
    if embedding_model is None:
        embedding_model = OllamaEmbeddings() # Instantiate your custom embedding model
    print("FAISS index and embedding model loaded.")

# Call this function once at startup
load_faiss_index_and_model()

# Database connection details - these should ideally come from environment variables
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "your_database_name") # Replace with actual DB name
DB_USER = os.getenv("DB_USER", "your_username") # Replace with actual DB user
DB_PASSWORD = os.getenv("DB_PASSWORD", "your_password") # Replace with actual DB password

def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    conn = psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASSWORD)
    return conn

def get_all_interpreters_from_db() -> List[Dict[str, Any]]:
    """Fetches all interpreter data from the database."""
    interpreters_data = []
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=extras.DictCursor)
        # Assuming 'interpreters' is the table name and columns match the interpreter data structure
        cur.execute("""
            SELECT 
                name, education, graduation_year, gender, specialties, keywords, 
                client_feedback, client_rating, field_evaluation, field_rating, 
                project_history, teaching_experience, primary_specializations, languages
            FROM interpreters;
        """)
        for row in cur.fetchall():
            interpreters_data.append(dict(row))
        cur.close()
    except Exception as e:
        print(f"Database query error: {e}")
    finally:
        if conn:
            conn.close()
    return interpreters_data

# Removed parse_evaluation_csv and hardcoded interpreter data

def filter_and_rank_interpreters(
    project_language: str,
    industry_sectors: List[str],
    required_personnel_count: int,
    project_description: str # Detailed project requirements for embedding
) -> List[Dict[str, Any]]:
    """
    Filters and ranks interpreters based on project requirements using FAISS for embedding similarity.

    Args:
        project_language: The language pair required for the project (e.g., "한국어-영어").
        industry_sectors: A list of up to 3 industry sectors for the project.
        required_personnel_count: The number of interpreters required for the project.
        project_description: A detailed description of the project for embedding similarity.

    Returns:
        A list of dictionaries, where each dictionary represents a ranked interpreter
        with their full data and a 'score' indicating their fit.
    """
    all_interpreters = get_all_interpreters_from_db()
    
    # 1st Stage Filtering: Language and Industry Sectors
    filtered_interpreters = []
    for interpreter in all_interpreters:
        # Language Filtering
        # Assuming 'languages' column in DB stores a string like "한국어-영어,영어-한국어"
        interpreter_languages = [lang.strip() for lang in interpreter.get('languages', '').split(',') if lang.strip()]
        if project_language not in interpreter_languages:
            continue

        # Industry Sector Filtering (primary_specializations)
        # Assuming 'primary_specializations' is a comma-separated string
        interpreter_specializations = [spec.strip() for spec in interpreter.get('primary_specializations', '').split(',') if spec.strip()]
        
        # Check if any of the project's industry sectors match interpreter's specializations
        industry_match = False
        for sector in industry_sectors:
            if sector in interpreter_specializations:
                industry_match = True
                break
        if not industry_match:
            continue
            
        filtered_interpreters.append(interpreter)

    if not filtered_interpreters:
        print("No interpreters found after 1st stage filtering.")
        return []

    # 2nd Stage Filtering and Ranking: Embedding Similarity using FAISS
    if embedding_model is None or faiss_index is None:
        load_faiss_index_and_model() # Ensure model and index are loaded
        if embedding_model is None or faiss_index is None:
            print("Error: FAISS index or embedding model could not be loaded.")
            return []

    # Load interpreter_name to FAISS_ID mapping from PKL file
    interpreter_faiss_map = {}
    try:
        with open(FAISS_PKL_PATH, 'rb') as f:
            interpreter_faiss_map = pickle.load(f)
    except FileNotFoundError:
        print(f"Error: FAISS PKL file not found at {FAISS_PKL_PATH}. Cannot map interpreters to embeddings.")
        return []
    except Exception as e:
        print(f"Error loading FAISS PKL file: {e}")
        return []

    # Embed project description
    project_embedding = np.array(embedding_model.embed_query(project_description)).astype('float32').reshape(1, -1)

    # Filter interpreters that have an embedding in the FAISS index
    interpreters_with_embeddings = []
    faiss_ids_to_search = []
    for interpreter in filtered_interpreters:
        faiss_id = interpreter_faiss_map.get(interpreter['name'])
        if faiss_id is not None:
            interpreters_with_embeddings.append(interpreter)
            faiss_ids_to_search.append(faiss_id)
    
    if not interpreters_with_embeddings:
        print("No filtered interpreters have embeddings in the FAISS index.")
        return []

    # Perform FAISS search (conceptual, as FAISS index is for pre-computed embeddings)
    # For now, let's simulate FAISS search by re-encoding and calculating similarity for filtered ones
    # This is not the most efficient way to use FAISS, but demonstrates the logic.
    # A better approach would be to store interpreter embeddings in the DB or a separate file
    # and then use FAISS to search against those pre-computed embeddings.

    # Re-encoding filtered interpreters for similarity calculation (less efficient but works)
    interpreter_texts = []
    interpreter_name_to_data = {inter['name']: inter for inter in interpreters_with_embeddings}
    for interpreter in interpreters_with_embeddings:
        text_to_embed = f"{interpreter.get('specialties', '')} {interpreter.get('keywords', '')} {interpreter.get('project_history', '')}"
        interpreter_texts.append(text_to_embed)
    
    if not interpreter_texts:
        print("No interpreter texts to embed for similarity calculation.")
        return []

    interpreter_embeddings = np.array(embedding_model.embed_documents(interpreter_texts)).astype('float32')

    # Calculate cosine similarity between project embedding and interpreter embeddings
    # Using numpy for dot product
    project_embedding_norm = np.linalg.norm(project_embedding)
    interpreter_embeddings_norm = np.linalg.norm(interpreter_embeddings, axis=1)

    similarities = np.dot(project_embedding, interpreter_embeddings.T)[0] / (project_embedding_norm * interpreter_embeddings_norm)

    ranked_interpreters_with_score = []
    for i, interpreter in enumerate(interpreters_with_embeddings):
        interpreter['score'] = similarities[i]
        ranked_interpreters_with_score.append(interpreter)

    # Sort by score in descending order
    ranked_interpreters_with_score.sort(key=lambda x: x.get('score', 0), reverse=True)

    # Select (required_personnel_count + 2) interpreters
    final_selection_count = required_personnel_count + 2
    final_interpreters = ranked_interpreters_with_score[:final_selection_count]

    return final_interpreters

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
                maintainAspectRatio: true,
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
                maintainAspectRatio: true,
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
                maintainAspectRatio: true,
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
        # This method needs significant modification to combine multiple reports dynamically.
        # For now, it will just concatenate them or use a simplified template.
        # The original save_to_html is designed for exactly two.
        # This is a placeholder for a more sophisticated templating system.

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
        .section-title {{ background: #34495e; color: white; padding: 10px 20px; margin: 20px 0 15px 0; border-radius: 5px; font-weight: bold; font-size: 1.2em; }}
        .llm-content {{ background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #01135D; margin: 15px 0; white-space: pre-line; font-size: 1.1em; line-height: 1.6; }}
        .recommendation-header {{ display: flex; align-items: center; gap: 15px; margin-bottom: 20px; }}
        .rank-badge {{ display: inline-block; width: 40px; height: 40px; border-radius: 50%; background-color: #01135D; color: white; text-align: center; line-height: 40px; font-weight: bold; font-size: 1.2em; }}
        .recommendation-title {{ margin: 0; font-size: 1.8em; color: #01135D; }}
        .score-table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        .score-table th, .score-table td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        .score-table th {{ background-color: #f8f9fa; font-weight: bold; }}
        .score-cell {{ font-weight: bold; color: #01135D; }}
        .flex-container {{ display: flex; justify-content: space-between; align-items: stretch; gap: 30px; margin: 30px 0; }}
        .chart-section {{ flex: 1; max-width: 500px; display: flex; flex-direction: column; }}
        .scores-section {{ flex: 1; max-width: 500px; }}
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
                    <canvas id=\"skillsRadarChart_{i}\" width=\"400\" height=\"400\"></canvas>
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
                responsive: true, maintainAspectRatio: true, scales: {{ r: {{ beginAtZero: true, max: 100, ticks: {{ stepSize: 20 }} }} }}, plugins: {{ legend: {{ position: 'top' }} }} 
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