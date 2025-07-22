"""
Base Document Processor - 공통 문서 처리 기능
POC 수준 구현으로 보안 고려사항 제외
"""
import os
import json
import base64
import logging
from pathlib import Path
import boto3
import fitz  # PyMuPDF
import time
import urllib3
from ..common import config

# SSL 경고 비활성화 (POC용)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 로깅 설정
logger = logging.getLogger(__name__)

def get_bedrock_client():
    """Bedrock Runtime 클라이언트 생성"""
    aws_config = config.get_aws_config()
    return boto3.client(
        service_name='bedrock-runtime',
        **aws_config
    )

class BaseDocumentProcessor:
    """모든 문서 처리기의 기본 클래스"""
    
    def __init__(self, input_dir="scard_images", output_dir="converted_images"):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.bedrock = get_bedrock_client()
        
        # 디렉토리 확인
        if not self.input_dir.exists():
            logger.warning(f"Creating input directory: {self.input_dir}")
            self.input_dir.mkdir(exist_ok=True)

    def get_available_files(self):
        """입력 폴더에서 지원되는 파일 목록 반환"""
        supported_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp']
        files = []
        
        if not self.input_dir.exists():
            logger.warning(f"Input directory '{self.input_dir}' does not exist")
            return files
            
        for file_path in self.input_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
                files.append(file_path)
        
        return sorted(files)

    def convert_pdf_to_png(self, pdf_path: Path) -> Path:
        """PDF를 PNG로 변환 (첫 페이지만)"""
        doc = fitz.open(pdf_path)
        page = doc.load_page(0)
        mat = fitz.Matrix(300/72, 300/72)  # 300 DPI
        pix = page.get_pixmap(matrix=mat)
        out_file = self.output_dir / f"{pdf_path.stem}.png"
        pix.save(str(out_file))
        doc.close()
        logger.info(f"Converted PDF to PNG: {pdf_path} -> {out_file}")
        return out_file

    def convert_pdf_all_pages_to_png(self, pdf_path: Path) -> list:
        """PDF의 모든 페이지를 PNG로 변환"""
        doc = fitz.open(pdf_path)
        png_files = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            mat = fitz.Matrix(300/72, 300/72)  # 300 DPI
            pix = page.get_pixmap(matrix=mat)
            out_file = self.output_dir / f"{pdf_path.stem}_page_{page_num+1}.png"
            pix.save(str(out_file))
            png_files.append(out_file)
            logger.info(f"Converted PDF page {page_num+1} to PNG: {out_file}")
        
        doc.close()
        return png_files

    def prepare_all_images(self, file_path: Path) -> list:
        """모든 이미지 준비 (PDF는 모든 페이지)"""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        suffix = file_path.suffix.lower()
        if suffix == '.pdf':
            return self.convert_pdf_all_pages_to_png(file_path)
        elif suffix in ['.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
            logger.info(f"Using original image: {file_path}")
            return [file_path]
        else:
            raise ValueError(f"Unsupported file type: {file_path}")

    def encode_image(self, img_path: Path) -> str:
        """이미지를 base64로 인코딩"""
        return base64.b64encode(img_path.read_bytes()).decode('utf-8')

    def call_llm_with_images(self, images_data: list, prompt: str) -> dict:
        """이미지들과 프롬프트로 LLM 호출 (재시도 로직 포함)"""
        content = [{"type": "text", "text": prompt}]
        
        for img_data in images_data:
            content.append({
                "type": "image", 
                "source": {
                    "type": "base64",
                    "media_type": img_data["media_type"],
                    "data": img_data["data"]
                }
            })
        
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4000,
            "temperature": 0,
            "messages": [
                {
                    "role": "user",
                    "content": content
                }
            ]
        }
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(f"Calling LLM (attempt {attempt + 1}/{max_retries})...")
                start_time = time.time()
                
                response = self.bedrock.invoke_model(
                    modelId=config.BEDROCK_MODEL_ID,
                    body=json.dumps(payload),
                    contentType="application/json"
                )
                
                elapsed_time = time.time() - start_time
                logger.info(f"LLM response received in {elapsed_time:.2f} seconds")
                
                body = json.loads(response['body'].read().decode('utf-8'))
                return body
                
            except Exception as e:
                logger.error(f"LLM call failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.info(f"Waiting {wait_time} seconds before retry...")
                    time.sleep(wait_time)
                else:
                    raise e

    def extract_json_from_response(self, response: dict) -> dict:
        """LLM 응답에서 JSON 데이터 추출"""
        try:
            content = response.get('content', [])
            if content and len(content) > 0:
                text = content[0].get('text', '')
                json_start = text.find('{')
                json_end = text.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    json_str = text[json_start:json_end]
                    return json.loads(json_str)
            return {}
        except Exception as e:
            logger.error(f"Error extracting JSON from response: {e}")
            return {"error": "Failed to extract JSON from response", "raw_text": text if 'text' in locals() else ""}

    def list_files(self):
        """사용 가능한 파일 목록 출력"""
        files = self.get_available_files()
        print(f"Available files in '{self.input_dir}' folder:")
        if not files:
            print("  No supported files found")
        else:
            for file_path in files:
                print(f"  - {file_path.name}")
        return files