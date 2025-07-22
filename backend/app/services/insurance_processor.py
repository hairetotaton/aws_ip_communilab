"""
Insurance Document Processor - 보험 문서 처리기
보험료 납입증명서 처리
"""
import json
import logging
from pathlib import Path
from .base_processor import BaseDocumentProcessor

logger = logging.getLogger(__name__)

# 기존 프롬프트 그대로 사용

# 보험료 납입증명서 처리용 프롬프트  
INSURANCE_CERT_PROMPT = """
입력된 이미지는 '보험료 납입증명서'입니다.
아래 다섯 가지 항목의 내용을 추출해서 JSON 형태로 반환해 주세요.

1. 보험계약자명: 보험 계약자의 이름
2. 보험 계약일: 계약일, 가입일 등 보험을 최초로 가입한 날자. "2025년 07월 02일" 형태의 값으로 반환한다.
3. 총납입보험료: 과거부터 현재까지 납입한 보험료의 총 합계 금액. 
   입력된 이미지에는 매 월 납입하는 금액과 전체 합계 금액이 모두 기재되어 있음.
   매 월 납입하는 금액은 '1회 보험료, '월 보험료', '납입보험료' 등의 용어로 표기되어 있음.
   이 중 반드시 현재까지 납입액의 전체 합계 금액을 의미하는 '총납입액', '총납입보험료'를 파악하여 표기함. (숫자만, 쉼표 제거)
4. 보험사명: 문서를 발행한 보험회사의 이름
5. 발행일자: 문서가 발행된 날짜 (보통 문서 하단에 위치)

적격 조건:
• 가입 6개월 이상 경과
• 누적 납입 90만원 이상  
• 본인 계약자

JSON 형태로 반환:
{
  "보험계약자명": "추출된 이름",
  "보험 계약일": "추출된 가입일자",
  "총납입보험료": "추출된 숫자금액",
  "보험사명": "추출된 보험사 이름",
  "발행일자": "추출된 날짜"
}
"""


class InsuranceDocumentProcessor(BaseDocumentProcessor):
    """보험 문서 처리기 - 보험료 납입증명서"""
    
    def __init__(self, input_dir="scard_images", output_dir="converted_images"):
        super().__init__(input_dir, output_dir)

    def process_insurance_certificate(self, img_paths: list) -> dict:
        """보험료 납입증명서 처리"""
        try:
            images_data = []
            for img_path in img_paths:
                img_b64 = self.encode_image(img_path)
                media_type = f"image/{img_path.suffix.lower().lstrip('.')}"
                images_data.append({"data": img_b64, "media_type": media_type})
            
            logger.info(f"Processing insurance certificate from {len(img_paths)} image(s)...")
            response = self.call_llm_with_images(images_data, INSURANCE_CERT_PROMPT)
            return self.extract_json_from_response(response)
            
        except Exception as e:
            logger.error(f"Error processing insurance certificate: {e}")
            return {"error": str(e)}

    def process_single_file(self, file_path: Path) -> dict:
        """단일 보험료 납입증명서 파일 처리"""
        try:
            # 1. 문서를 이미지로 변환 (PDF의 경우 모든 페이지)
            img_paths = self.prepare_all_images(file_path)
            
            if not img_paths:
                raise ValueError("Could not convert or find any images for the file.")
            
            # 2. LLM을 사용하여 정보 추출
            extracted_data = self.process_insurance_certificate(img_paths)
            
            # 3. 최종 결과 구성
            result = {
                "file_name": file_path.name,
                "total_pages": len(img_paths),
                "status": "success",
                "extracted_data": extracted_data
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            return {
                "file_name": file_path.name,
                "error": str(e),
                "status": "error"
            }

    def process_all_files(self) -> list:
        """입력 폴더의 모든 파일을 처리"""
        files = self.get_available_files()
        
        if not files:
            logger.warning(f"No supported files found in '{self.input_dir}' directory")
            return []
        
        results = []
        for file_path in files:
            logger.info(f"--- Processing file: {file_path.name} ---")
            result = self.process_single_file(file_path)
            results.append(result)
            logger.info(f"--- Finished processing: {file_path.name} ---")
        
        return results