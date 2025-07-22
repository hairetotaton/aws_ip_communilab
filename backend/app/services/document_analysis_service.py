import boto3
import json
import asyncio
import base64
import datetime
from typing import AsyncGenerator, Dict, Optional, Tuple
import logging
from dotenv import load_dotenv
import os

load_dotenv()

logger = logging.getLogger(__name__)

class DocumentAnalysisService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.inference_profile_arn = "arn:aws:bedrock:us-east-1:538712951629:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0"
        self.aws_region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        
    def create_bedrock_client(self):
        """AWS Bedrock 클라이언트 생성"""
        return boto3.client(
            'bedrock-runtime',
            region_name=self.aws_region,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
        )
    
    def get_document_analysis_prompt(self):
        """문서 분석을 위한 프롬프트 생성"""
        # 한국 시간대 설정
        try:
            import pytz
            korean_tz = pytz.timezone('Asia/Seoul')
            current_time = datetime.datetime.now(korean_tz)
        except:
            # pytz가 없거나 오류가 있을 경우 수동으로 9시간 추가
            current_time = datetime.datetime.now() + datetime.timedelta(hours=9)
        
        return f"""당신은 금융 문서 분석 전문가입니다. 
        
현재 날짜: {current_time.strftime('%Y년 %m월 %d일')}

업로드된 문서(잔액증명서 또는 거래내역서)를 정확히 분석하여 다음 정보를 추출해주세요:

## 필수 추출 정보:
1. **현재 잔액**: 증명서에 표시된 정확한 잔액 금액 (숫자만, 쉼표 제거)
2. **은행명**: 증명서를 발행한 은행 이름
3. **계좌번호**: 표시된 계좌번호 (마스킹 처리되어 있을 수 있음)
4. **예금주명**: 계좌 소유자 이름
5. **발급일**: 증명서 발급 날짜 (YYYY-MM-DD 형식)
6. **1금융권 여부**: 해당 은행이 1금융권인지 판단
7. **법적 제한사항**: 질권, 압류, 지급정지, 가압류 사실 유무 (반드시 확인)

## 검증 기준:
- 현재 잔액이 500,000원 이상인지 확인
- 발급일이 오늘 날짜({current_time.strftime('%Y년 %m월 %d일')}) 기준으로 5일 이내인지 확인
- 1금융권 은행인지 확인
- 질권, 압류, 지급정지, 가압류가 없는지 확인 (이러한 제한사항이 있으면 카드 발급 불가)

## 응답 형식:
간결하고 명확하게 다음과 같이 응답하세요:

[문서 종류] 분석을 완료했습니다.

은행명: [은행명]
예금주: [예금주명]
잔액: [금액]원
발급일: [날짜]
법적 제한사항: 질권 설정, 압류, 지급정지, 가압류 사실 없음 (또는 해당사항이 있는 경우 구체적으로 명시)

검증 결과: 
- 잔액 요건: [충족/미충족] (500,000원 이상)
- 발급일 요건: [충족/미충족] (5일 이내)
- 법적 제한사항: [없음/있음]
- 1금융권 여부: [해당/미해당]

종합 결과: [모든 요건을 충족합니다 / 일부 요건이 충족되지 않습니다]

절대 별표나 굵은 글씨를 사용하지 마세요.
중요: 잔액증명서와 거래내역서는 모두 카드 발급을 위한 유효한 서류입니다.

## 법적 제한사항 확인 방법:
- 잔액증명서에 "질권설정", "압류", "지급정지", "가압류" 등의 문구가 있는지 확인
- 특별한 제한사항 표시 란이 있는지 확인
- 계좌 상태나 비고란에 제한사항이 기재되어 있는지 확인
- 이러한 표시가 없으면 "법적 제한사항: 질권 설정, 압류, 지급정지, 가압류 사실 없음"으로 표시"""
    
    async def analyze_document(self, file_contents: bytes, filename: str) -> AsyncGenerator[str, None]:
        """문서를 분석하는 비동기 제너레이터"""
        self.logger.info(f"Starting document analysis for {filename}")
        
        try:
            bedrock = self.create_bedrock_client()
            
            # 파일 확장자 확인
            file_ext = filename.lower().split('.')[-1]
            
            # PDF 파일인 경우 이미지로 변환
            if file_ext == 'pdf':
                self.logger.info("Converting PDF to image")
                try:
                    import fitz  # PyMuPDF
                    
                    # PDF 열기
                    pdf_document = fitz.open(stream=file_contents, filetype="pdf")
                    
                    # 첫 페이지를 이미지로 변환
                    page = pdf_document[0]
                    mat = fitz.Matrix(2, 2)  # 2x 확대
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("png")
                    
                    # PNG로 변환
                    base64_image = base64.b64encode(img_data).decode('utf-8')
                    media_type = "image/png"
                    
                    pdf_document.close()
                except Exception as e:
                    self.logger.error(f"Error converting PDF to image: {e}")
                    yield "PDF 파일을 이미지로 변환하는 중 오류가 발생했습니다."
                    return
            else:
                # 이미지 파일인 경우 직접 인코딩
                base64_image = base64.b64encode(file_contents).decode('utf-8')
                media_type = f"image/{file_ext}" if file_ext in ['jpg', 'jpeg', 'png'] else "image/jpeg"
            
            # Claude에게 보낼 메시지 구성
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": "이 이미지를 분석해주세요."
                        }
                    ]
                }
            ]
            
            # Claude API 호출
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 10000,
                "messages": messages,
                "system": self.get_document_analysis_prompt(),
                "temperature": 0.3  # 더 정확한 분석을 위해 낮은 temperature
            }
            
            response = bedrock.invoke_model(
                modelId=self.inference_profile_arn,
                body=json.dumps(body)
            )
            
            # 응답 파싱
            response_body = json.loads(response['body'].read())
            response_text = response_body['content'][0]['text']
            
            # 스트리밍 시뮬레이션
            chunk_size = 20
            for i in range(0, len(response_text), chunk_size):
                yield response_text[i:i+chunk_size]
                await asyncio.sleep(0.02)
                
        except Exception as e:
            self.logger.error(f"Document analysis error: {str(e)}")
            error_msg = f"문서 분석 중 오류가 발생했습니다: {str(e)}"
            yield error_msg
    
    def parse_analysis_result(self, analysis_text: str) -> Dict[str, any]:
        """분석 결과를 파싱하여 구조화된 데이터로 변환"""
        result = {
            "bank_name": None,
            "account_holder": None,
            "balance": None,
            "issue_date": None,
            "legal_restrictions": None,
            "balance_sufficient": False,
            "date_valid": False,
            "legal_clear": False,
            "is_primary_bank": False,
            "all_requirements_met": False
        }
        
        try:
            lines = analysis_text.split('\n')
            for line in lines:
                if '은행명:' in line:
                    result['bank_name'] = line.split('은행명:')[1].strip()
                elif '예금주:' in line:
                    result['account_holder'] = line.split('예금주:')[1].strip()
                elif '잔액:' in line and '원' in line:
                    balance_str = line.split('잔액:')[1].replace('원', '').strip()
                    result['balance'] = int(balance_str.replace(',', ''))
                elif '발급일:' in line:
                    result['issue_date'] = line.split('발급일:')[1].strip()
                elif '법적 제한사항:' in line and '검증 결과' not in line:
                    result['legal_restrictions'] = line.split('법적 제한사항:')[1].strip()
                    # Check if there are no legal restrictions
                    if '없음' in result['legal_restrictions'] or '사실 없음' in result['legal_restrictions']:
                        result['legal_clear'] = True
                elif '잔액 요건:' in line:
                    result['balance_sufficient'] = '충족' in line
                elif '발급일 요건:' in line:
                    result['date_valid'] = '충족' in line
                elif '검증 결과' in analysis_text and '법적 제한사항:' in line:
                    # This is the verification result section
                    if '없음' in line:
                        result['legal_clear'] = True
                elif '1금융권 여부:' in line:
                    result['is_primary_bank'] = '해당' in line
                elif '종합 결과:' in line:
                    result['all_requirements_met'] = '모든 요건을 충족합니다' in line
            
        except Exception as e:
            self.logger.error(f"Error parsing analysis result: {e}")
        
        return result
    
    def get_insurance_analysis_prompt(self):
        """보험 서류 분석을 위한 프롬프트 생성"""
        # 한국 시간대 설정
        try:
            import pytz
            korean_tz = pytz.timezone('Asia/Seoul')
            current_time = datetime.datetime.now(korean_tz)
        except:
            # pytz가 없거나 오류가 있을 경우 수동으로 9시간 추가
            current_time = datetime.datetime.now() + datetime.timedelta(hours=9)
        
        return f"""당신은 보험 문서 분석 전문가입니다. 
        
현재 날짜: {current_time.strftime('%Y년 %m월 %d일')}

업로드된 보험납입증명서를 정확히 분석하여 다음 정보를 추출해주세요:

## 필수 추출 정보:
1. **보험사명**: 증명서를 발행한 보험사 이름
2. **피보험자명**: 보험 가입자 이름
3. **총납입보험료**: 현재까지 납입한 누적 보험료 총액 (숫자만, 쉼표 제거)
4. **가입일**: 보험 가입 날짜 (YYYY-MM-DD 형식)
5. **가입기간**: 보험 가입 후 경과 기간 (개월 수)
6. **발급일**: 증명서 발급 날짜 (YYYY-MM-DD 형식)

## 검증 기준:
- 가입 6개월 이상 경과인지 확인  
- 누적 납입 90만원 이상인지 확인
- 본인 계약자인지 확인
- 위 모든 조건을 충족해야 함

## 응답 형식:
간결하고 명확하게 다음과 같이 응답하세요:

보험납입증명서 분석을 완료했습니다.

보험사명: [보험사명]
피보험자: [피보험자명]
총납입보험료: [금액]원
가입일: [날짜]
가입기간: [개월]개월
발급일: [날짜]

검증 결과:
- 가입기간 요건: [충족/미충족] (6개월 이상)
- 누적납입 요건: [충족/미충족] (90만원 이상)
- 본인계약 요건: [충족/미충족] (본인 계약자)

종합 결과: [조건을 충족합니다 / 조건을 충족하지 않습니다]

절대 별표나 굵은 글씨를 사용하지 마세요.
중요: 가입 6개월 이상, 누적 납입 90만원 이상, 본인 계약자 모든 조건을 충족해야 합니다."""
    
    async def analyze_insurance_document(self, file_contents: bytes, filename: str) -> AsyncGenerator[str, None]:
        """보험 서류를 분석하는 비동기 제너레이터"""
        self.logger.info(f"Starting insurance document analysis for {filename}")
        
        try:
            bedrock = self.create_bedrock_client()
            
            # 파일 확장자 확인
            file_ext = filename.lower().split('.')[-1]
            
            # PDF 파일인 경우 이미지로 변환
            if file_ext == 'pdf':
                self.logger.info("Converting PDF to image")
                try:
                    import fitz  # PyMuPDF
                    import io
                    from PIL import Image
                    
                    # PDF 열기
                    pdf_document = fitz.open(stream=file_contents, filetype="pdf")
                    
                    # 첫 페이지를 이미지로 변환
                    page = pdf_document[0]
                    mat = fitz.Matrix(2, 2)  # 2x 확대
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.tobytes("png")
                    
                    # PNG로 변환
                    base64_image = base64.b64encode(img_data).decode('utf-8')
                    media_type = "image/png"
                    
                    pdf_document.close()
                except Exception as e:
                    self.logger.error(f"Error converting PDF to image: {e}")
                    yield "PDF 파일을 이미지로 변환하는 중 오류가 발생했습니다."
                    return
            else:
                # 이미지 파일인 경우 직접 인코딩
                base64_image = base64.b64encode(file_contents).decode('utf-8')
                media_type = f"image/{file_ext}" if file_ext in ['jpg', 'jpeg', 'png'] else "image/jpeg"
            
            # Claude에게 보낼 메시지 구성
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": "이 보험납입증명서를 분석해주세요."
                        }
                    ]
                }
            ]
            
            # Claude API 호출
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 10000,
                "messages": messages,
                "system": self.get_insurance_analysis_prompt(),
                "temperature": 0.3  # 더 정확한 분석을 위해 낮은 temperature
            }
            
            response = bedrock.invoke_model(
                modelId=self.inference_profile_arn,
                body=json.dumps(body)
            )
            
            # 응답 파싱
            response_body = json.loads(response['body'].read())
            response_text = response_body['content'][0]['text']
            
            # 스트리밍 시뮬레이션
            chunk_size = 20
            for i in range(0, len(response_text), chunk_size):
                yield response_text[i:i+chunk_size]
                await asyncio.sleep(0.02)
                
        except Exception as e:
            self.logger.error(f"Insurance document analysis error: {str(e)}")
            error_msg = f"보험 서류 분석 중 오류가 발생했습니다: {str(e)}"
            yield error_msg
    
    def parse_insurance_analysis_result(self, analysis_text: str) -> Dict[str, any]:
        """보험 서류 분석 결과를 파싱하여 구조화된 데이터로 변환"""
        result = {
            "insurance_company": None,
            "policy_holder": None,
            "monthly_premium": None,
            "subscription_date": None,
            "subscription_period": None,
            "issue_date": None,
            "premium_sufficient": False,
            "period_sufficient": False,
            "meets_criteria": False
        }
        
        try:
            lines = analysis_text.split('\n')
            for line in lines:
                if '보험사명:' in line:
                    result['insurance_company'] = line.split('보험사명:')[1].strip()
                elif '피보험자:' in line:
                    result['policy_holder'] = line.split('피보험자:')[1].strip()
                elif '월 보험료:' in line and '원' in line:
                    premium_str = line.split('월 보험료:')[1].replace('원', '').strip()
                    result['monthly_premium'] = int(premium_str.replace(',', ''))
                elif '가입일:' in line:
                    result['subscription_date'] = line.split('가입일:')[1].strip()
                elif '가입기간:' in line and '개월' in line:
                    period_str = line.split('가입기간:')[1].replace('개월', '').strip()
                    result['subscription_period'] = int(period_str)
                elif '발급일:' in line:
                    result['issue_date'] = line.split('발급일:')[1].strip()
                elif '월 보험료 요건:' in line:
                    result['premium_sufficient'] = '충족' in line
                elif '가입기간 요건:' in line:
                    result['period_sufficient'] = '충족' in line
                elif '종합 결과:' in line:
                    result['meets_criteria'] = '조건을 충족합니다' in line
            
        except Exception as e:
            self.logger.error(f"Error parsing insurance analysis result: {e}")
        
        return result
    
    def validate_bank_document(self, analysis_result: Dict[str, any]) -> Tuple[bool, str]:
        """은행 서류 검증"""
        if not analysis_result['all_requirements_met']:
            reasons = []
            if not analysis_result['balance_sufficient']:
                reasons.append("잔액이 500,000원 미만입니다")
            if not analysis_result['date_valid']:
                reasons.append("발급일이 5일을 초과했습니다")
            if not analysis_result['legal_clear']:
                reasons.append("법적 제한사항이 있습니다")
            if not analysis_result['is_primary_bank']:
                reasons.append("1금융권 은행이 아닙니다")
            
            return False, f"서류 검증 실패: {', '.join(reasons)}"
        
        return True, "은행 서류 확인이 완료되었습니다."