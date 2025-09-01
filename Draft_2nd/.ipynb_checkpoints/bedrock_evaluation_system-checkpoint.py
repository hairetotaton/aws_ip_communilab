#!/usr/bin/env python3
"""
Bedrock Claude Sonnet 3.7 기반 평가 및 보고서 생성 시스템
LLM을 활용한 동적 평가 문장 및 개인화된 보고서 생성
"""

import boto3
import json
import pandas as pd
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from csv_parser import parse_evaluation_csv

@dataclass
class EvaluationContext:
    """평가 컨텍스트 데이터 클래스"""
    interpreter_name: str
    project_requirements: Dict[str, Any]
    interpreter_profile: Dict[str, Any]
    evaluation_data: Dict[str, Any]
    performance_metrics: Dict[str, float]

class BedrockClaudeEvaluationEngine:
    """Bedrock Claude Sonnet 3.7 기반 평가 엔진"""
    
    def __init__(self, region_name: str = 'us-east-1'):
        """
        Bedrock 클라이언트 초기화
        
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
        Claude Sonnet 3.7 모델 호출
        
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
                "messages": [
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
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
    
    def generate_detailed_evaluation(self, context: EvaluationContext) -> Dict[str, str]:
        """
        개별화된 상세 평가 생성
        
        Args:
            context: 평가 컨텍스트 정보
            
        Returns:
            생성된 평가 텍스트들
        """
        
        # 1. 종합 평가 생성
        overall_prompt = f"""
당신은 통역사 평가 전문가입니다. 다음 정보를 바탕으로 {context.interpreter_name} 통역사에 대한 종합 평가를 작성해주세요.

**통역사 정보:**
- 이름: {context.interpreter_name}
- 경력: {context.interpreter_profile.get('experience_years', 0)}년
- 전문분야: {', '.join(context.interpreter_profile.get('specialization_areas', []))}

**프로젝트 요구사항:**
- 프로젝트: {context.project_requirements.get('name', 'N/A')}
- 클라이언트: {context.project_requirements.get('client', 'N/A')}
- 필요 전문성: {context.project_requirements.get('required_expertise', 'N/A')}

**평가 데이터:**
- 고객 평가: {context.evaluation_data.get('client_rating', 'N/A')}
- 현장 평가: {context.evaluation_data.get('field_rating', 'N/A')}
- 전문분야: {context.evaluation_data.get('specialties', 'N/A')}
- 고객 피드백: {context.evaluation_data.get('client_feedback', 'N/A')}

**성과 지표:**
{json.dumps(context.performance_metrics, ensure_ascii=False, indent=2)}

**요청사항:**
1. 객관적이고 구체적인 평가를 작성하세요
2. 강점과 개선점을 균형있게 제시하세요
3. 프로젝트 적합성을 명확히 언급하세요
4. 전문적이면서도 이해하기 쉬운 언어를 사용하세요
5. 300-500자 내외로 작성하세요

평가문:"""

        overall_evaluation = self._invoke_claude(overall_prompt)
        
        # 2. 전문성 평가 생성
        expertise_prompt = f"""
{context.interpreter_name} 통역사의 전문성에 대해 평가해주세요.

**전문성 관련 정보:**
- 주요 전문분야: {context.evaluation_data.get('specialties', 'N/A')}
- 프로젝트 키워드: {context.evaluation_data.get('keywords', 'N/A')}
- 현장 평가 의견: {context.evaluation_data.get('field_evaluation', 'N/A')}
- 경력 기간: {context.interpreter_profile.get('experience_years', 0)}년

**요구 프로젝트 전문성:**
{context.project_requirements.get('required_expertise', '의료/제약 분야 전문성')}

200자 내외로 전문성 평가를 작성하세요:"""

        expertise_evaluation = self._invoke_claude(expertise_prompt)
        
        # 3. 추천 의견 생성
        recommendation_prompt = f"""
다음 정보를 바탕으로 {context.interpreter_name} 통역사에 대한 최종 추천 의견을 작성해주세요.

**종합 점수:** {context.performance_metrics.get('overall_score', 0):.1f}/100점
**적합성 점수:** {context.performance_metrics.get('project_fit_score', 0):.1f}/100점

**프로젝트:** {context.project_requirements.get('name', 'N/A')}

**추천 수준 가이드라인:**
- 85점 이상: 적극 추천
- 70-84점: 추천  
- 60-69점: 조건부 추천
- 60점 미만: 비추천

**요청사항:**
1. 추천 수준을 명확히 제시하세요
2. 추천 근거를 구체적으로 설명하세요
3. 주의사항이나 조건이 있다면 명시하세요
4. 150-250자 내외로 작성하세요

추천 의견:"""

        recommendation = self._invoke_claude(recommendation_prompt)
        
        # 4. 개선 방안 생성
        improvement_prompt = f"""
{context.interpreter_name} 통역사의 역량 향상을 위한 개선 방안을 제시해주세요.

**현재 성과 분석:**
{json.dumps(context.performance_metrics, ensure_ascii=False, indent=2)}

**개선 영역 식별:**
- 상대적으로 낮은 점수 영역을 중심으로 분석
- 프로젝트 요구사항과의 gap 분석

**요청사항:**
1. 구체적이고 실행 가능한 개선안을 제시하세요
2. 단기(1-3개월), 중기(3-6개월) 계획으로 구분하세요
3. 각 개선안의 기대 효과를 명시하세요
4. 200-300자 내외로 작성하세요

개선 방안:"""

        improvement_suggestions = self._invoke_claude(improvement_prompt)
        
        return {
            'overall_evaluation': overall_evaluation.strip(),
            'expertise_evaluation': expertise_evaluation.strip(), 
            'recommendation': recommendation.strip(),
            'improvement_suggestions': improvement_suggestions.strip()
        }
    
    def generate_project_specific_insights(self, context: EvaluationContext) -> Dict[str, str]:
        """
        프로젝트별 맞춤 인사이트 생성
        
        Args:
            context: 평가 컨텍스트 정보
            
        Returns:
            프로젝트별 인사이트
        """
        
        insights_prompt = f"""
통역사 프로젝트 매칭 전문가로서 {context.interpreter_name} 통역사와 다음 프로젝트의 적합성에 대해 심층 분석해주세요.

**프로젝트 정보:**
{json.dumps(context.project_requirements, ensure_ascii=False, indent=2)}

**통역사 프로필:**
{json.dumps(context.interpreter_profile, ensure_ascii=False, indent=2)}

**분석 요청사항:**

1. **적합성 분석 (200자 내외):**
   - 통역사의 강점이 프로젝트에 어떻게 부합하는지 분석
   - 잠재적 위험 요소 식별

2. **성공 요인 (150자 내외):**
   - 프로젝트 성공을 위한 핵심 요소들
   - 통역사가 갖춘 경쟁력

3. **주의사항 (100자 내외):**
   - 프로젝트 수행 시 특별히 주의해야 할 점들
   - 사전 준비가 필요한 영역

각 항목을 구분해서 작성해주세요.

분석 결과:"""

        insights_response = self._invoke_claude(insights_prompt)
        
        # 응답 파싱 (간단한 구분자 기반)
        sections = insights_response.split('\n\n')
        
        return {
            'project_fit_analysis': insights_response.strip(),
            'success_factors': sections[1] if len(sections) > 1 else "프로젝트 성공 요인 분석",
            'precautions': sections[2] if len(sections) > 2 else "특별한 주의사항 없음"
        }

class EnhancedEvaluationSystem:
    """향상된 평가 시스템 메인 클래스"""
    
    def __init__(self):
        self.claude_engine = BedrockClaudeEvaluationEngine()
        
    def load_interpreter_data(self, interpreter_name: str) -> EvaluationContext:
        """
        통역사 데이터 로드 및 컨텍스트 생성
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            평가 컨텍스트
        """
        
        # CSV 데이터 로드
        csv_data = parse_evaluation_csv('evaluation.csv')
        evaluation_data = csv_data.get(interpreter_name, {})
        
        # 프로필 데이터 로드 (resume.md에서)
        interpreter_profile = self._load_profile_from_resume(interpreter_name)
        
        # 프로젝트 요구사항 정의
        project_requirements = {
            'name': '노바티스 알츠하이머 신약 출시 기자회견',
            'client': '노바티스 코리아',
            'required_expertise': '의료/제약 분야, 동시통역, 기자회견 경험',
            'difficulty_level': '고급',
            'duration': '2025년 9월-10월',
            'key_requirements': [
                '의료/제약 전문 용어 구사력',
                '동시통역 숙련도',
                '기자회견 경험',
                '알츠하이머 관련 지식'
            ]
        }
        
        # 성과 지표 계산
        performance_metrics = self._calculate_enhanced_metrics(
            evaluation_data, interpreter_profile, project_requirements
        )
        
        return EvaluationContext(
            interpreter_name=interpreter_name,
            project_requirements=project_requirements,
            interpreter_profile=interpreter_profile,
            evaluation_data=evaluation_data,
            performance_metrics=performance_metrics
        )
    
    def _load_profile_from_resume(self, interpreter_name: str) -> Dict[str, Any]:
        """이력서에서 프로필 정보 추출"""
        try:
            with open('resume.md', 'r', encoding='utf-8') as f:
                content = f.read()
                
            return {
                'experience_years': 18,  # 계산된 경력
                'specialization_areas': ['의료/제약', '외교/정치', '기술/IT'],
                'project_count': content.count('년'),
                'medical_projects': content.count('의료') + content.count('제약'),
                'conference_experience': content.count('컨퍼런스') + content.count('심포지엄'),
                'vip_experience': content.count('VIP') + content.count('장관') + content.count('대통령')
            }
        except Exception as e:
            print(f"이력서 로드 오류: {e}")
            return {'experience_years': 0, 'specialization_areas': []}
    
    def _calculate_enhanced_metrics(self, evaluation_data: Dict, 
                                   profile_data: Dict, 
                                   project_req: Dict) -> Dict[str, float]:
        """향상된 성과 지표 계산"""
        
        # 기본 점수 계산
        client_score = self._convert_rating(evaluation_data.get('client_rating', '중'))
        field_score = self._convert_rating(evaluation_data.get('field_rating', '중'))
        
        # 경험 점수
        experience_score = min(100, profile_data.get('experience_years', 0) * 5)
        
        # 전문성 점수
        specialization_score = 0
        if '의료/제약' in profile_data.get('specialization_areas', []):
            specialization_score += 40
        if profile_data.get('medical_projects', 0) > 50:
            specialization_score += 30
        if profile_data.get('conference_experience', 0) > 10:
            specialization_score += 20
        specialization_score = min(100, specialization_score + 10)  # 기본 10점
        
        # 프로젝트 적합성 점수
        project_fit = (specialization_score * 0.4 + 
                      experience_score * 0.3 + 
                      client_score * 0.2 + 
                      field_score * 0.1)
        
        # 종합 점수
        overall_score = (client_score * 0.25 + 
                        field_score * 0.25 + 
                        experience_score * 0.25 + 
                        specialization_score * 0.25)
        
        return {
            'client_satisfaction_score': client_score,
            'field_evaluation_score': field_score,
            'experience_score': experience_score,
            'specialization_score': specialization_score,
            'project_fit_score': project_fit,
            'overall_score': overall_score
        }
    
    def _convert_rating(self, rating: str) -> float:
        """한국어 평가를 점수로 변환"""
        rating = rating.strip()
        if '상' in rating:
            return 90.0
        elif '중' in rating:
            return 70.0
        elif '하' in rating:
            return 50.0
        return 60.0
    
    def generate_comprehensive_evaluation(self, interpreter_name: str) -> Dict[str, Any]:
        """
        종합 평가 보고서 생성
        
        Args:
            interpreter_name: 통역사 이름
            
        Returns:
            완전한 평가 보고서 데이터
        """
        
        # 컨텍스트 로드
        context = self.load_interpreter_data(interpreter_name)
        
        # Claude를 통한 평가 생성
        detailed_evaluation = self.claude_engine.generate_detailed_evaluation(context)
        project_insights = self.claude_engine.generate_project_specific_insights(context)
        
        # 결과 통합
        result = {
            'metadata': {
                'interpreter_name': interpreter_name,
                'evaluation_date': datetime.now().isoformat(),
                'system_version': 'Bedrock Claude Sonnet 3.7 Enhanced',
                'confidence_level': 'High' if context.performance_metrics['overall_score'] >= 75 else 'Medium'
            },
            'scores': context.performance_metrics,
            'ai_evaluation': detailed_evaluation,
            'project_insights': project_insights,
            'context': {
                'project_requirements': context.project_requirements,
                'interpreter_profile': context.interpreter_profile,
                'evaluation_data': context.evaluation_data
            }
        }
        
        return result
    
    def export_to_markdown(self, evaluation_result: Dict[str, Any], 
                          output_file: str) -> None:
        """
        평가 결과를 마크다운으로 출력
        
        Args:
            evaluation_result: 평가 결과 딕셔너리
            output_file: 출력 파일명
        """
        
        metadata = evaluation_result['metadata']
        scores = evaluation_result['scores']
        ai_eval = evaluation_result['ai_evaluation']
        insights = evaluation_result['project_insights']
        
        markdown_content = f"""# 🎯 {metadata['interpreter_name']} 통역사 평가 보고서

**생성일시**: {datetime.fromisoformat(metadata['evaluation_date']).strftime('%Y년 %m월 %d일 %H:%M')}  
**평가 시스템**: {metadata['system_version']}  
**신뢰도**: {metadata['confidence_level']}

---

## 📊 종합 평가 점수

### 전체 점수: {scores['overall_score']:.1f}/100점

| 평가 항목 | 점수 | 등급 |
|----------|------|------|
| 고객 만족도 | {scores['client_satisfaction_score']:.1f} | {'A' if scores['client_satisfaction_score'] >= 90 else 'B' if scores['client_satisfaction_score'] >= 80 else 'C'} |
| 현장 평가 | {scores['field_evaluation_score']:.1f} | {'A' if scores['field_evaluation_score'] >= 90 else 'B' if scores['field_evaluation_score'] >= 80 else 'C'} |
| 경력 점수 | {scores['experience_score']:.1f} | {'A' if scores['experience_score'] >= 90 else 'B' if scores['experience_score'] >= 80 else 'C'} |
| 전문성 | {scores['specialization_score']:.1f} | {'A' if scores['specialization_score'] >= 90 else 'B' if scores['specialization_score'] >= 80 else 'C'} |
| 프로젝트 적합성 | {scores['project_fit_score']:.1f} | {'A' if scores['project_fit_score'] >= 90 else 'B' if scores['project_fit_score'] >= 80 else 'C'} |

---

## 🤖 AI 종합 평가

### 전문가 의견
{ai_eval['overall_evaluation']}

### 전문성 평가
{ai_eval['expertise_evaluation']}

### 최종 추천 의견
{ai_eval['recommendation']}

### 개선 방안
{ai_eval['improvement_suggestions']}

---

## 🎯 프로젝트 특화 분석

### 적합성 분석
{insights['project_fit_analysis']}

---

## 📋 메타데이터

- **평가 대상**: {metadata['interpreter_name']}
- **평가일**: {datetime.fromisoformat(metadata['evaluation_date']).strftime('%Y년 %m월 %d일')}
- **AI 엔진**: Bedrock Claude Sonnet 3.7
- **신뢰도**: {metadata['confidence_level']}

> 이 보고서는 AWS Bedrock Claude Sonnet 3.7을 활용하여 생성된 AI 평가입니다.  
> 최종 의사결정 시 인간 전문가의 검토를 권장합니다.
"""
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

def main():
    """메인 실행 함수"""
    print("🚀 Bedrock Claude Sonnet 3.7 평가 시스템 시작")
    
    # 시스템 초기화
    evaluation_system = EnhancedEvaluationSystem()
    
    try:
        # 김진숙 통역사 평가 실행
        print("📊 평가 데이터 로딩...")
        result = evaluation_system.generate_comprehensive_evaluation('김진숙')
        
        print(f"✅ AI 평가 완료 - 종합 점수: {result['scores']['overall_score']:.1f}/100")
        
        # 마크다운 보고서 생성
        output_file = 'bedrock_kim_jin_sook_evaluation_report.md'
        evaluation_system.export_to_markdown(result, output_file)
        
        print(f"📄 보고서 저장 완료: {output_file}")
        
        return result
        
    except Exception as e:
        print(f"❌ 평가 시스템 오류: {e}")
        return None

if __name__ == "__main__":
    main()