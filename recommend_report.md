import boto3
import json
import pandas as pd
import os
from datetime import datetime
from typing import Dict, List, Any
import warnings
import re
warnings.filterwarnings('ignore')

def parse_evaluation_csv(filename: str):
    interpreters = {
        '김진숙': {
            'name': '김진숙',
            'education': '한국외국어대학교 통역번역대학원',
            'graduation_year': '2006.2',
            'gender': '여',
            'specialties': '의료. 제약. 보건, 노무, 자동차, 외교, 농업',
            'keywords': '의료. 제약. 의학. 보건. 노무. 자동차. 대통령. 외교. 안보. 정상회의. 장관. 차관. 장차관. 국제회의. 국제행사. 미디어. 기자회견',
            'client_feedback': '1. 의료. 제약\n대한비뇨내시경로봇학회 - 너무 좋았다\n화이자 제품관련 기자 인터뷰 통역 - 너무 좋았다.\n\n2. 제약+노무\nGE Healthcare 에서 통역 너무 감사하다며 통역사 선물 별도 챙겨줌',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n1. 고객사가 놓치는 사항들을 통역사 의무가 아님에도 행사 자체에 언어로 인한 사고가 나지 않게끔, 자발적으로 나서서 행사 전에 해결함.\n\n<행사 당일>\n1. 대선배급임에도 불구하고, always on time. never late. being humble.\n2. 영한 >> 한영\n3. 영한 동시통역을 빨리 따라잡음. 앞에서부터 빨리 잘라내는 능력이 뛰어남\n4. 예기치 않은 상황이 생겼을 때, 목소리에 당황스러움이 그대로 뭍어남.\n-> 사전자료 공유 여부에 영향을 많이 받는 스타일',
            'field_rating': '상',
            'project_history': 'GE Healthcare - 노무, 대한비뇨내시경로봇학회',
            'teaching_experience': 'x'
        },
        
        '김혜지': {
            'name': '김혜지',
            'education': '이화여자대학교 통역번역대학원',
            'graduation_year': '2020.02',
            'gender': '여',
            'specialties': '제약. 의학',
            'keywords': '제약. 의학. 보건.',
            'client_feedback': '1. 의료. 제약\n대한비뇨내시경로봇학회 - 좋았다',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n1. 불가피하게 자료 수급이 지연되는 상황에서, 불안감을 겉으로 표출하지 않음\n\n<행사 당일>\n1. On time\n2. 차분한 애티튜드 (당황해야 할 상황에서도 외적으로는 차분함 유지)',
            'field_rating': '중',
            'project_history': '대한비뇨내시경로봇학회',
            'teaching_experience': 'o'
        },
        
        '박선임': {
            'name': '박선임',
            'education': '한국외국어대학교 통역번역대학원',
            'graduation_year': '2007.0',
            'gender': '남',
            'specialties': '무기. 안보. 국방',
            'keywords': '국방. 안보. 무기. ICT. IT. AI. 자동화. DX. 자동차. 법률. 법. 국제회의. 국제행사. 미디어. 기자회견',
            'client_feedback': '맥라랜: 너무 꼼꼼히 잘해주셨다\n삼성전자 MX: 너무 잘해주셨다 다음에도 박은욱 선생님으로 부탁드린다.\n국방연구원(김예슬 연구원님): 전문용어에 대한 이해도가 높다.',
            'client_rating': '상',
            'field_evaluation': '<행사 전>\n- 자료를 꼼꼼히 살펴보고, 에이전시/고객사가 놓친 부분을 찾아내어 문의주는 경우가 많음\n\n<행사 당일>\n3년동안 고객사 컴플레인 받은적 1건도 X\n애티튜드. 통역퀄러티. 만족도 100%',
            'field_rating': '상',
            'project_history': '24.5.30 국방연구원\n24.9.24 국방연구원\n24.10.18 국방연구원',
            'teaching_experience': 'x'
        },
        
        '이수희': {
            'name': '이수희',
            'education': '이화여자대학교 통역번역대학원',
            'graduation_year': '2004.0',
            'gender': '여',
            'specialties': 'IT. ICT. 법. 자동차. 기후, 환경, 소비재',
            'keywords': '삼성전자, 구글, 법률사무소, 이케아, 기후, 환경, 자동차, 신제품, 신제품 론칭, 기자회견, 포르쉐, 재규어, 애스턴마틴, 맥라렌, 아우디, 폭스바겐, 현대자동차, 페라리, 볼보, 레고',
            'client_feedback': '삼성전자MX: 본인들이 이희승쌤에게 잘렸다고 표현할 정도로, 통역실력에 무한신뢰를 보내고 있음\n\n럭셔리 자동차 브랜드: 기존 경력이 충분하시고, 여성 통역사여서 본인들의 요구조건에 맞고 기자들이 통역을 이슈로 컴플레인 걸지 않는 몇 안되는 통역사라고 지칭함',
            'client_rating': '상',
            'field_evaluation': '<총평>\n1. 원어민급 영어\n2. 삼성전자 임원이 반할 정도의 높은 현업 이해도 + 순발력 + 애티튜드\n3. 현장의 돌발상황에 매우 잘 대처함.\n4. 고객사의 애드립에도 통역의 속도가 비슷하게 유지됨.',
            'field_rating': '중',
            'project_history': '',
            'teaching_experience': 'x'
        }
    }
    
    return interpreters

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
    
    def load_interpreter_data(self, interpreter_name: str) -> Dict[str, Any]:
        """
        통역사 데이터 로드
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            통역사 정보 딕셔너리
        """
        csv_data = parse_evaluation_csv('evaluation.csv')
        evaluation_data = csv_data.get(interpreter_name, {})
        
        # 이력서 데이터 로드
        try:
            with open('resume.md', 'r', encoding='utf-8') as f:
                resume_content = f.read()
        except:
            resume_content = "이력서 정보 없음"
        
        return {
            'name': interpreter_name,
            'evaluation': evaluation_data,
            'resume': resume_content[:2000],  # 처음 2000자만 사용
            'client_rating': evaluation_data.get('client_rating', '중'),
            'field_rating': evaluation_data.get('field_rating', '중'),
            'specialties': evaluation_data.get('specialties', 'N/A'),
            'keywords': evaluation_data.get('keywords', 'N/A'),
            'client_feedback': evaluation_data.get('client_feedback', 'N/A'),
            'field_evaluation': evaluation_data.get('field_evaluation', 'N/A')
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
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>핵심인력 추천 보고서: 역량비교 분석(MVP) - 순위별 추천</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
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
    <div class="container">
        <div class="header">
            <h1>핵심인력 추천 보고서: 역량비교 분석(MVP)</h1>
            <div class="subtitle">노바티스 알츠하이머 신약 출시 기자회견 - {primary_report_data['generation_time']}</div>           
        </div>

        <!-- 1. 개요 섹션 -->
        <div class="section">
            <div class="section-title">개요</div>
            <div class="llm-content">{primary_report_data['llm_summary']}</div>
        </div>

        <!-- 2. 통역사 역량 비교 분석 차트 -->
        <div class="comparison-chart-container">
            <div class="section-title">통역사 역량 비교 분석</div>
            <canvas id="comparisonChart" width="800" height="300"></canvas>
        </div>

        <!-- 3. 1순위 통역사 평가 -->
        <div class="section">
            <div class="recommendation-header">
                <span class="rank-badge">1</span>
                <h2 class="recommendation-title">{primary_metadata['interpreter_name']} 평가</h2>
            </div>
            <!-- AI 종합 평가 -->
            <div class="section-title primary-section">AI 종합 평가</div>
            <div class="llm-content">{primary_report_data['llm_evaluation']}</div>
        
            <!-- 1순위 통역사의 레이더 차트 및 점수 평가 -->
            <div class="flex-container">
                <div class="chart-section">
                    <div class="chart-title">{primary_metadata['interpreter_name']} 전문 역량 평가</div>
                    <canvas id="primarySkillsRadarChart" width="400" height="400"></canvas>
                </div>
                <div class="scores-section">
                    <div class="chart-title">점수 평가</div>
                    <table class="score-table">
                        <tr>
                            <th>평가 항목</th>
                            <th>점수</th>
                        </tr>
                        <tr>
                            <td>전문성 (Expertise)</td>
                            <td class="score-cell">{primary_scores['technical_expertise']}</td>
                        </tr>
                        <tr>
                            <td>정확성 (Accuracy)</td>
                            <td class="score-cell">{primary_scores['language_proficiency']}</td>
                        </tr>
                        <tr>
                            <td>경력 (Experience)</td>
                            <td class="score-cell">{primary_scores['client_satisfaction']}</td>
                        </tr>
                        <tr>
                            <td>신뢰성 (Reliability)</td>
                            <td class="score-cell">{primary_scores['field_response']}</td>
                        </tr>
                        <tr>
                            <td>타깃업계평가 (Target Industry Fit)</td>
                            <td class="score-cell">{primary_scores['project_fit']}</td>
                        </tr>
                        <tr>
                            <td><strong>종합 점수</strong></td>
                            <td class="score-cell"><strong>{primary_scores['overall_score']}</strong></td>
                        </tr>
                    </table>
                </div>
            </div>
        </div>

        <!-- 4. 2순위 통역사 평가 -->
        <div class="section">
            <div class="recommendation-header">
                <span class="rank-badge secondary">2</span>
                <h2 class="recommendation-title secondary">{secondary_metadata['interpreter_name']} 평가</h2>
            </div>
            <!-- AI 종합 평가 -->
            <div class="section-title secondary-section">AI 종합 평가</div>
            <div class="llm-content">{secondary_report_data['llm_evaluation']}</div>
        
            <!-- 레이더 차트 및 점수 평가 -->
            <!-- 2순위 통역사의 레이더 차트 및 점수 평가 -->
<div class="flex-container">
    <div class="chart-section">
        <div class="chart-title">{secondary_metadata['interpreter_name']} 전문 역량 평가</div>
        <canvas id="secondarySkillsRadarChart" width="400" height="400"></canvas>
    </div>
    <div class="scores-section">
        <div class="chart-title">점수 평가</div>
        <table class="score-table">
            <tr>
                <th>평가 항목</th>
                <th>점수</th>
            </tr>
            <tr>
                <td>전문성 (Expertise)</td>
                <td class="score-cell">{secondary_scores['technical_expertise']}</td>
            </tr>
            <tr>
                <td>정확성 (Accuracy)</td>
                <td class="score-cell">{secondary_scores['language_proficiency']}</td>
            </tr>
            <tr>
                <td>경력 (Experience)</td>
                <td class="score-cell">{secondary_scores['client_satisfaction']}</td>
            </tr>
            <tr>
                <td>신뢰성 (Reliability)</td>
                <td class="score-cell">{secondary_scores['field_response']}</td>
            </tr>
            <tr>
                <td>타깃업계평가 (Target Industry Fit)</td>
                <td class="score-cell">{secondary_scores['project_fit']}</td>
            </tr>
            <tr>
                <td><strong>종합 점수</strong></td>
                <td class="score-cell"><strong>{secondary_scores['overall_score']}</strong></td>
            </tr>
        </table>
    </div>
</div>
        </div>

        <div class="footer">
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
    
    def evaluate_and_rank_interpreters(self, interpreter_names: List[str], output_format: str = 'both') -> Dict[str, str]:
        """
        여러 통역사를 평가하고 순위별로 보고서 생성
        
        Args:
            interpreter_names: 통역사 이름 리스트
            output_format: 출력 형식 ('html', 'markdown', 'both')
            
        Returns:
            생성된 파일명들 딕셔너리
        """
        print(f"총 {len(interpreter_names)}명의 통역사 LLM 평가 시작...")
        
        # 각 통역사 평가 결과 생성
        results = {}
        reports = []
        
        for interpreter_name in interpreter_names:
            print(f"{interpreter_name} 통역사 평가 중...")
            data = self.load_interpreter_data(interpreter_name)
            
            # 각 통역사의 점수 및 프로젝트 적합성 평가
            # (실제로는 LLM이 이 평가를 하겠지만, 여기서는 간단한 휴리스틱 사용)
            is_medical = '의료' in data['specialties'] or '제약' in data['specialties']
            client_rating_score = {'상': 90, '중': 75, '하': 60}.get(data['client_rating'], 70)
            field_rating_score = {'상': 90, '중': 75, '하': 60}.get(data['field_rating'], 70)
            
            # 프로젝트 적합성 점수 (의료/제약 분야 가중치 높게)
            project_fit = 90 if is_medical else 70
            
            # 종합 점수 계산
            overall_score = (client_rating_score * 0.3) + (field_rating_score * 0.3) + (project_fit * 0.4)
            
            reports.append({
                'name': interpreter_name,
                'score': overall_score,
                'data': data
            })
        
        # 점수에 따라 정렬
        reports.sort(key=lambda x: x['score'], reverse=True)
        
        # 상위 2명만 선택
        top_interpreters = reports[:2]
        
        if len(top_interpreters) < 2:
            print("평가할 통역사가 2명 미만입니다. 최소 2명의 통역사가 필요합니다.")
            return {}
        
        # 1순위 통역사 평가 보고서 생성
        primary_name = top_interpreters[0]['name']
        primary_report = self.generate_llm_report(primary_name, is_primary=True)
        
        # 2순위 통역사 평가 보고서 생성
        secondary_name = top_interpreters[1]['name']
        secondary_report = self.generate_llm_report(secondary_name, is_primary=False)
        
        # 파일명 생성
        results = {}
    
        # HTML 보고서 생성
        if output_format in ['html', 'both']:
            html_file = 'llm_evaluation_report.html'
            self.save_to_html(primary_report, secondary_report, html_file)
            results['html'] = html_file
            print(f"HTML 보고서 생성: {html_file}")
    
        # 마크다운 보고서 생성  
        if output_format in ['markdown', 'both']:
            md_file = 'llm_evaluation_report.md'
            self.save_to_markdown(primary_report, secondary_report, md_file)
            results['markdown'] = md_file
            print(f"마크다운 보고서 생성: {md_file}")
        
        print(f"LLM 순위 평가 완료!")
        print(f"1순위 추천: {primary_name}")
        print(f"2순위 추천: {secondary_name}")
        
        return results
    
    def generate_report_for_interpreter(self, interpreter_name: str, output_format: str = 'both') -> Dict[str, str]:
        """
        단일 통역사에 대한 보고서 생성
    
        Args:
            interpreter_name: 통역사 이름
            output_format: 출력 형식 ('html', 'markdown', 'both')
        
        Returns:
            생성된 파일명들 딕셔너리
        """
        print(f"{interpreter_name} 통역사 LLM 평가 시작...")
    
        # 비교를 위한 두 번째 통역사 선택 (하드코딩)
        csv_data = parse_evaluation_csv('evaluation.csv')
        all_names = list(csv_data.keys())
    
        if len(all_names) < 2:
            print("비교할 통역사가 부족합니다. 최소 2명의 통역사 정보가 필요합니다.")
            return {}
        
        # 선택된 통역사가 아닌 다른 통역사를 2순위로 설정
        secondary_name = next((name for name in all_names if name != interpreter_name), None)
        if not secondary_name:
            print("비교할 두 번째 통역사를 찾을 수 없습니다.")
            return {}
    
        # 각 통역사 평가 보고서 생성
        primary_report = self.generate_llm_report(interpreter_name, is_primary=True)
        secondary_report = self.generate_llm_report(secondary_name, is_primary=False)
    
        # 파일명 생성
        results = {}
    
        # HTML 보고서 생성
        if output_format in ['html', 'both']:
            # 고정된 이름으로 파일 생성
            html_file = 'llm_evaluation_report.html'
            self.save_to_html(primary_report, secondary_report, html_file)
            results['html'] = html_file
            print(f"HTML 보고서 생성: {html_file}")
    
        # 마크다운 보고서 생성  
        if output_format in ['markdown', 'both']:
            # 고정된 이름으로 파일 생성
            md_file = 'llm_evaluation_report.md'
            self.save_to_markdown(primary_report, secondary_report, md_file)
            results['markdown'] = md_file
            print(f"마크다운 보고서 생성: {md_file}")
    
        print(f"LLM 평가 완료: {interpreter_name}!")
    
        return results

print("LLM 보고서 생성기 클래스 정의 완료")


# LLM 평가 보고서 생성 (HTML + 마크다운)
if generator and selected_interpreter:
    # print(f"통역사 LLM 평가 시작...")
    # print("-" * 50)
    
    try:
        # 보고서 생성 (HTML + 마크다운)
        start_time = datetime.now()
        output_files = generator.generate_report_for_interpreter(selected_interpreter, 'both')
        end_time = datetime.now()
        
        duration = (end_time - start_time).total_seconds()
        
        print(f"\nLLM 보고서 생성 완료!")
        print(f"생성된 파일들:")
        for format_type, filename in output_files.items():
            print(f"  {format_type.upper()}: {filename}")
            if os.path.exists(filename):
                file_size = os.path.getsize(filename) / 1024
                print(f"     크기: {file_size:.1f}KB")
        
        print(f"총 소요 시간: {duration:.1f}초")
        
        llm_report_files = output_files
        generation_success = True
        
    except Exception as e:
        # print(f"LLM 보고서 생성 오류: {e}")
        # print("AWS Bedrock 권한이나 네트워크 연결을 확인해주세요")
        llm_report_files = None
        generation_success = False
        
else:
    print("시스템이 준비되지 않았거나 통역사가 선택되지 않았습니다")
    llm_report_files = None
    generation_success = False
    
    
    
    
    
    
    
    
    
    