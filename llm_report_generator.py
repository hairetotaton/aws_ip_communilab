#!/usr/bin/env python3
"""
컴팩트한 LLM 전용 보고서 생성 시스템
Bedrock Claude Sonnet 3.7만을 사용한 순수 AI 평가 보고서 생성
"""

import boto3
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any
from csv_parser import parse_evaluation_csv

class CompactLLMReportGenerator:
    """LLM 전용 컴팩트 보고서 생성기"""
    
    def __init__(self, region_name: str = 'us-east-1'):
        """
        Bedrock Claude 클라이언트 초기화
        
        Args:
            region_name: AWS 리전명
        """
        self.bedrock = boto3.client(
            service_name='bedrock-runtime',
            region_name=region_name
        )
        self.model_id = 'anthropic.claude-3-5-sonnet-20241022-v2:0'
    
    def _invoke_claude(self, prompt: str, max_tokens: int = 4000) -> str:
        """
        Claude 모델 호출
        
        Args:
            prompt: 입력 프롬프트
            max_tokens: 최대 토큰 수
            
        Returns:
            Claude 응답 텍스트
        """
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
            print(f"❌ Bedrock 호출 오류: {e}")
            return "평가 생성 중 오류가 발생했습니다."
    
    def load_interpreter_data(self, interpreter_name: str) -> Dict[str, Any]:
        """
        통역사 데이터 로드
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            통역사 정보 딕셔너리
        """
        # CSV 데이터 로드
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
    
    def generate_llm_report(self, interpreter_name: str) -> Dict[str, Any]:
        """
        LLM을 사용한 완전한 평가 보고서 생성
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            생성된 보고서 데이터
        """
        # 데이터 로드
        data = self.load_interpreter_data(interpreter_name)
        
        # 종합 평가 프롬프트
        comprehensive_prompt = f"""
당신은 통역사 평가 전문가입니다. 다음 정보를 바탕으로 {interpreter_name} 통역사에 대한 완전한 평가 보고서를 작성해주세요.

**통역사 정보:**
- 이름: {data['name']}
- 고객 평가: {data['client_rating']}
- 현장 평가: {data['field_rating']}
- 전문 분야: {data['specialties']}
- 주요 키워드: {data['keywords']}
- 고객 피드백: {data['client_feedback']}
- 현장 평가 의견: {data['field_evaluation']}

**이력서 정보:**
{data['resume']}

**프로젝트 요구사항:**
- 프로젝트: 노바티스 알츠하이머 신약 출시 기자회견
- 클라이언트: 노바티스 코리아
- 필요 전문성: 의료/제약 분야, 동시통역, 기자회견 경험
- 예상 기간: 2025년 9-10월

**작성 요청사항:**

1. **종합 평가 (300-400자)**
   - 통역사의 전반적인 역량과 프로젝트 적합성 평가
   - 강점과 개선점을 균형있게 제시
   - 구체적이고 객관적인 분석

2. **전문성 분석 (200-250자)**
   - 의료/제약 분야 전문성 수준
   - 관련 경험과 지식 평가
   - 프로젝트 요구사항과의 부합도

3. **추천 의견 (150-200자)**
   - 명확한 추천 수준 (적극추천/추천/조건부추천/비추천)
   - 추천 근거 또는 조건 제시
   - 프로젝트 성공 가능성 평가

4. **개선 방안 (200-250자)**
   - 구체적이고 실행 가능한 개선 방안
   - 단기/중기 계획 구분
   - 기대 효과 명시

5. **점수 평가 (각 항목별 100점 만점)**
   - 전문 지식: _점
   - 언어 능력: _점
   - 고객 만족도: _점
   - 현장 대응력: _점
   - 프로젝트 적합성: _점
   - 종합 점수: _점

각 섹션을 명확히 구분하여 작성해주세요.
"""

        # Claude 호출
        llm_response = self._invoke_claude(comprehensive_prompt, max_tokens=6000)
        
        # 결과 구성
        result = {
            'metadata': {
                'interpreter_name': interpreter_name,
                'generation_date': datetime.now().isoformat(),
                'system': 'LLM-Only Bedrock Claude Sonnet 3.7',
                'model_id': self.model_id
            },
            'input_data': data,
            'llm_evaluation': llm_response,
            'generation_time': datetime.now().strftime('%Y년 %m월 %d일 %H:%M:%S')
        }
        
        return result
    
    def save_to_markdown(self, report_data: Dict[str, Any], output_file: str) -> None:
        """
        보고서를 마크다운 파일로 저장
        
        Args:
            report_data: 보고서 데이터
            output_file: 출력 파일명
        """
        metadata = report_data['metadata']
        
        markdown_content = f"""# 🤖 {metadata['interpreter_name']} 통역사 LLM 평가 보고서

**생성일시**: {report_data['generation_time']}  
**평가 시스템**: {metadata['system']}  
**모델**: {metadata['model_id']}

---

## 📊 AI 종합 평가

{report_data['llm_evaluation']}

---

## 📋 평가 메타데이터

- **평가 대상**: {metadata['interpreter_name']}
- **생성 일시**: {report_data['generation_time']}
- **AI 모델**: Bedrock Claude Sonnet 3.7
- **평가 방식**: LLM 전용 통합 평가

> 🤖 이 보고서는 AWS Bedrock Claude Sonnet 3.7을 활용하여 완전 자동 생성된 AI 평가입니다.
"""

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
    
    def generate_report_for_interpreter(self, interpreter_name: str) -> str:
        """
        지정된 통역사에 대한 완전한 보고서 생성 및 저장
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            생성된 파일명
        """
        print(f"🤖 {interpreter_name} 통역사 LLM 평가 시작...")
        
        # 보고서 생성
        report_data = self.generate_llm_report(interpreter_name)
        
        # 파일명 생성
        safe_name = interpreter_name.replace(' ', '_')
        output_file = f'llm_{safe_name}_evaluation_report.md'
        
        # 마크다운 저장
        self.save_to_markdown(report_data, output_file)
        
        print(f"✅ LLM 평가 완료 - 저장: {output_file}")
        
        return output_file

def main():
    """메인 실행 함수"""
    print("🚀 컴팩트 LLM 전용 보고서 생성기")
    print("=" * 50)
    
    # 시스템 초기화
    generator = CompactLLMReportGenerator()
    
    # 사용 가능한 통역사 확인
    try:
        csv_data = parse_evaluation_csv('evaluation.csv')
        interpreters = list(csv_data.keys())
        
        print(f"📊 등록된 통역사: {len(interpreters)}명")
        for i, name in enumerate(interpreters, 1):
            print(f"  {i}. {name}")
        
        # 기본 통역사 (김진숙) 보고서 생성
        default_interpreter = '김진숙' if '김진숙' in interpreters else interpreters[0]
        
        print(f"\n🎯 {default_interpreter} 통역사 보고서 생성 중...")
        output_file = generator.generate_report_for_interpreter(default_interpreter)
        
        print(f"\n🎉 완료! 생성된 파일: {output_file}")
        
        return output_file
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return None

if __name__ == "__main__":
    main()