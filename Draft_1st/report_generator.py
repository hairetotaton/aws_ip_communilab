#!/usr/bin/env python3
"""
Interpreter Evaluation Report Generator
Generates HTML reports for interpreter evaluations using evaluation.csv and resume.md
"""

import csv
import re
from datetime import datetime
from typing import Dict, List, Any
import json
from csv_parser import parse_evaluation_csv

class InterpreterReportGenerator:
    def __init__(self, csv_file: str, resume_file: str, template_file: str):
        self.csv_file = csv_file
        self.resume_file = resume_file
        self.template_file = template_file
        
    def load_csv_data(self) -> Dict[str, Dict[str, Any]]:
        """Load and parse evaluation data from CSV file"""
        raw_data = parse_evaluation_csv(self.csv_file)
        interpreters = {}
        
        for name, data in raw_data.items():
            interpreters[name] = {
                'name': data['name'],
                'education': data['education'],
                'graduation_year': data['graduation_year'],
                'client_rating': data['client_rating'],
                'field_rating': data['field_rating'],
                'keywords': data['keywords'],
                'specialties': data['specialties'],
                'client_feedback': data['client_feedback'],
                'positive_feedback': data['client_feedback'],
                'improvement_suggestions': '지속적인 발전과 개선을 통해 더욱 우수한 통역 서비스 제공을 기대합니다.',
                'field_evaluation': data['field_evaluation'],
                'project_history': data['project_history'],
                'technical_expertise': self.convert_rating(data['client_rating']),
                'language_proficiency': self.estimate_language_proficiency(data),
                'client_satisfaction': self.convert_rating(data['client_rating']),
                'field_response': self.convert_rating(data['field_rating']),
                'reliability': self.convert_rating(data['field_rating'])
            }
        
        return interpreters
    
    def estimate_language_proficiency(self, data: Dict[str, Any]) -> int:
        """Estimate language proficiency based on graduation year and ratings"""
        grad_year = float(data.get('graduation_year', '2010').replace('.0', '').replace('.2', ''))
        years_experience = 2025 - grad_year
        
        base_score = min(95, 70 + (years_experience * 1.2))  # Experience factor
        
        if data['client_rating'] == '상':
            base_score += 5
        elif data['client_rating'] == '하':
            base_score -= 10
            
        return int(max(60, min(95, base_score)))
    
    def extract_rating(self, rating_text: str) -> str:
        """Extract rating (상/중/하) from complex rating text"""
        if not rating_text:
            return '중'
        
        rating_text = rating_text.strip()
        if '상' in rating_text:
            return '상'
        elif '하' in rating_text:
            return '하'
        else:
            return '중'
    
    def convert_rating(self, rating: str) -> int:
        """Convert Korean rating to numerical score"""
        rating = rating.strip()
        if rating == '상':
            return 90
        elif rating == '중':
            return 70
        elif rating == '하':
            return 50
        return 60  # Default
    
    def get_rating_class(self, rating: str) -> str:
        """Get CSS class for rating badge"""
        rating = rating.strip()
        if rating == '상':
            return 'high'
        elif rating == '중':
            return 'medium'
        elif rating == '하':
            return 'low'
        return 'medium'
    
    def load_resume_data(self, interpreter_name: str) -> Dict[str, Any]:
        """Extract relevant data from resume.md for specific interpreter"""
        resume_data = {
            'experience_years': 18,
            'start_year': 2006,
            'project_count': 0,
            'specialization_areas': [],
            'recent_projects': []
        }
        
        try:
            with open(self.resume_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # Extract project count
                project_matches = re.findall(r'(\d{4}년?\s*\d{1,2}월?)', content)
                resume_data['project_count'] = len(project_matches)
                
                # Extract specialization areas
                if '의료' in content or '제약' in content:
                    resume_data['specialization_areas'].append('의료/제약')
                if '외교' in content or '정치' in content:
                    resume_data['specialization_areas'].append('외교/정치')
                if 'IT' in content or '기술' in content:
                    resume_data['specialization_areas'].append('기술/IT')
                if '비즈니스' in content or '경영' in content:
                    resume_data['specialization_areas'].append('비즈니스')
                if '법률' in content:
                    resume_data['specialization_areas'].append('법률')
                
                # Extract recent projects (last 5 years)
                recent_pattern = r'(20(?:19|20|21|22|23|24)년.*?(?:\n|$))'
                recent_matches = re.findall(recent_pattern, content, re.MULTILINE)
                resume_data['recent_projects'] = recent_matches[:10]  # Top 10 recent
                
        except Exception as e:
            print(f"Error reading resume file: {e}")
        
        return resume_data
    
    def calculate_suitability_scores(self, interpreter_data: Dict[str, Any], resume_data: Dict[str, Any]) -> Dict[str, int]:
        """Calculate project suitability scores based on experience and expertise"""
        scores = {
            'medical_suitability': 60,
            'diplomatic_suitability': 70,
            'tech_suitability': 65,
            'business_suitability': 80,
            'legal_suitability': 50
        }
        
        # Boost scores based on specialization areas
        for area in resume_data['specialization_areas']:
            if area == '의료/제약':
                scores['medical_suitability'] = min(95, scores['medical_suitability'] + 25)
            elif area == '외교/정치':
                scores['diplomatic_suitability'] = min(95, scores['diplomatic_suitability'] + 20)
            elif area == '기술/IT':
                scores['tech_suitability'] = min(95, scores['tech_suitability'] + 25)
            elif area == '비즈니스':
                scores['business_suitability'] = min(95, scores['business_suitability'] + 15)
            elif area == '법률':
                scores['legal_suitability'] = min(95, scores['legal_suitability'] + 30)
        
        # Adjust based on overall ratings
        overall_factor = (interpreter_data['technical_expertise'] + 
                         interpreter_data['language_proficiency'] + 
                         interpreter_data['client_satisfaction']) / 3
        
        adjustment = (overall_factor - 70) * 0.3
        for key in scores:
            scores[key] = max(30, min(100, int(scores[key] + adjustment)))
        
        return scores
    
    def calculate_overall_score(self, interpreter_data: Dict[str, Any]) -> int:
        """Calculate overall score based on weighted criteria"""
        weights = {
            'technical_expertise': 0.30,
            'language_proficiency': 0.25,
            'client_satisfaction': 0.20,
            'field_response': 0.15,
            'reliability': 0.10
        }
        
        total_score = sum(
            interpreter_data[key] * weight 
            for key, weight in weights.items()
        )
        
        return int(total_score)
    
    def generate_project_list_html(self, projects: List[str]) -> str:
        """Generate HTML for project list display"""
        if not projects:
            return '<div class="project-item"><strong>프로젝트 정보</strong>이력서에서 추출된 프로젝트 정보를 표시합니다.</div>'
        
        html_parts = []
        for i, project in enumerate(projects[:8], 1):  # Show top 8 projects
            html_parts.append(f'''
                <div class="project-item">
                    <strong>프로젝트 {i}</strong>
                    {project.strip()}
                </div>
            ''')
        
        return ''.join(html_parts)
    
    def generate_final_recommendation(self, interpreter_data: Dict[str, Any], 
                                    overall_score: int, 
                                    suitability_scores: Dict[str, int]) -> str:
        """Generate final recommendation based on all evaluation data"""
        
        if overall_score >= 85:
            recommendation_level = "적극 추천"
            base_text = "우수한 전문성과 높은 고객 만족도를 바탕으로 다양한 프로젝트에 적극 추천합니다."
        elif overall_score >= 70:
            recommendation_level = "추천"
            base_text = "안정적인 역량과 경험을 바탕으로 적합한 프로젝트에 추천합니다."
        else:
            recommendation_level = "조건부 추천"
            base_text = "특정 분야에서의 추가 경험과 역량 강화 후 추천 가능합니다."
        
        # Find strongest area
        max_suitability = max(suitability_scores.values())
        strong_areas = [k.replace('_suitability', '') for k, v in suitability_scores.items() if v == max_suitability]
        
        area_map = {
            'medical': '의료/제약',
            'diplomatic': '외교/정치', 
            'tech': '기술/IT',
            'business': '비즈니스',
            'legal': '법률'
        }
        
        strong_area_names = [area_map.get(area, area) for area in strong_areas]
        
        if strong_area_names:
            specialty_text = f" 특히 {', '.join(strong_area_names)} 분야에서 높은 적합성을 보입니다."
        else:
            specialty_text = ""
        
        return f"{base_text}{specialty_text}"
    
    def generate_report(self, interpreter_name: str, output_file: str):
        """Generate complete HTML report for specified interpreter"""
        
        # Load data
        csv_data = self.load_csv_data()
        if interpreter_name not in csv_data:
            raise ValueError(f"Interpreter '{interpreter_name}' not found in CSV data")
        
        interpreter_data = csv_data[interpreter_name]
        resume_data = self.load_resume_data(interpreter_name)
        
        # Calculate derived metrics
        overall_score = self.calculate_overall_score(interpreter_data)
        suitability_scores = self.calculate_suitability_scores(interpreter_data, resume_data)
        
        # Load template
        with open(self.template_file, 'r', encoding='utf-8') as f:
            template = f.read()
        
        # Prepare template variables
        template_vars = {
            'interpreter_name': interpreter_name,
            'evaluation_date': datetime.now().strftime('%Y년 %m월 %d일'),
            'education': interpreter_data['education'],
            'graduation_year': interpreter_data['graduation_year'],
            'specialties': interpreter_data['specialties'],
            'experience_years': resume_data['experience_years'],
            'start_year': resume_data['start_year'],
            'keywords': interpreter_data['keywords'],
            'overall_score': overall_score,
            'client_rating': interpreter_data['client_rating'],
            'client_rating_class': self.get_rating_class(interpreter_data['client_rating']),
            'field_rating': interpreter_data['field_rating'],
            'field_rating_class': self.get_rating_class(interpreter_data['field_rating']),
            'recommendation_level': '추천' if overall_score >= 70 else '조건부 추천',
            'technical_expertise': interpreter_data['technical_expertise'],
            'language_proficiency': interpreter_data['language_proficiency'],
            'client_satisfaction': interpreter_data['client_satisfaction'],
            'field_response': interpreter_data['field_response'],
            'reliability': interpreter_data['reliability'],
            'positive_feedback': interpreter_data['positive_feedback'],
            'improvement_suggestions': interpreter_data['improvement_suggestions'],
            'field_evaluation_details': interpreter_data['field_evaluation'],
            'project_list_html': self.generate_project_list_html(resume_data['recent_projects']),
            'project_type': '의료/제약 분야 국제 컨퍼런스',
            'required_expertise': '의료 전문 용어, 동시통역, 고객 대응',
            'project_difficulty': '중상급',
            'final_recommendation': self.generate_final_recommendation(
                interpreter_data, overall_score, suitability_scores
            ),
            **suitability_scores
        }
        
        # Replace template variables
        for var_name, var_value in template_vars.items():
            template = template.replace('{{' + var_name + '}}', str(var_value))
        
        # Write output file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(template)
        
        return {
            'interpreter_name': interpreter_name,
            'overall_score': overall_score,
            'output_file': output_file,
            'suitability_scores': suitability_scores,
            'template_vars': template_vars
        }

def main():
    """Main execution function"""
    generator = InterpreterReportGenerator(
        csv_file='evaluation.csv',
        resume_file='resume.md',
        template_file='report_template.html'
    )
    
    # Debug: print available interpreters
    csv_data = generator.load_csv_data()
    print("Available interpreters:", list(csv_data.keys()))
    
    # Generate report for Kim Jin-Sook 
    try:
        result = generator.generate_report('김진숙', 'kim_jin_sook_evaluation_report.html')
        print(f"✅ Report generated successfully: {result['output_file']}")
        print(f"📊 Overall Score: {result['overall_score']}/100")
        print(f"🎯 Suitability Scores: {result['suitability_scores']}")
        return result
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        return None

if __name__ == "__main__":
    main()