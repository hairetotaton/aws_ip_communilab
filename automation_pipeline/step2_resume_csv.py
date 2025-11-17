#!/usr/bin/env python3
"""Process resume PDFs with AWS Bedrock and generate CSV output."""

from __future__ import annotations

import argparse
import os
import json
import base64
import logging
import shutil
import subprocess
from pathlib import Path
from typing import List
import boto3
import fitz
import pandas as pd
from datetime import datetime
import time
import urllib3
import re
from dotenv import load_dotenv
from transformers import AutoTokenizer

# Paths / env loading
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=False)

tokenizer = AutoTokenizer.from_pretrained('BAAI/bge-m3')

# SSL 경고 비활성화
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
tty = logging.StreamHandler()
logging.basicConfig(level=logging.INFO, handlers=[tty])
logger = logging.getLogger(__name__)
env = os.environ
env.setdefault("AWS_DEFAULT_REGION", "us-east-1")
env.setdefault("BEDROCK_ENDPOINT_URL", "https://bedrock-runtime.us-east-1.amazonaws.com")
MODEL_ID = env.get(
    "INFERENCE_PROFILE_ARN",
    "arn:aws:bedrock:us-east-1:602229900482:inference-profile/us.anthropic.claude-sonnet-4-5-20250929-v1:0"
)

# 이력서 내용 추출용 프롬프트 (JSON 형식 강제)
RESUME_EXTRACTION_PROMPT = """
입력된 이미지는 통역사 이력서의 한 페이지입니다.
아래 항목들에 해당하는 내용을 원문 그대로 추출하여 **유효한 JSON 형식**으로만 반환해주세요. JSON 외의 텍스트, 주석, 코드 블록 마커(```)는 포함시키지 마세요.
추출할 항목:
1. name: 통역사의 한글 이름 (글자 간 띄어쓰기 없이).
   '입력된 파일명에 존재하는 이름'과 '문서 첫 페이지 상단에 존재하는 이름'을 추출함.
   두 이름이 서로 일치하지 않을 경우, 파일명에 기재된 이름을 우선 적용해서 이름을 추출함.
2. education: 학력 정보 (복수 가능)
   - grad_year: 졸업년도
   - school_major: 학교명, 전공, 학위
3. work_experience: 직장경력/근무경력 (복수 가능). 관련 단어(예: 근무, 근무이력, 근무기간, 재직, 재직사항, 인하우스, 직장, 직장경력, 현업 등)
   - work_period: 재직 기간
   - employer_company: 근무 회사명
   - role_department: 역할/부서
4. certifications: 자격증 정보 (없으면 "n/a")
5. 프로젝트 정보: 통역, 동시통역, 순차통역, 번역 프로젝트 목록. 각 프로젝트를 client, pjt_content, pjt_period로 추출.
   프로젝트 분야를 판단하여 아래 18개 분야별 키(pjt_it ~ pjt_culture)에 해당 프로젝트 리스트를 배치.
   - client: 고객사명/주최기관명
   - pjt_content: 프로젝트 내용
   - pjt_period: 프로젝트 기간/시점 (없으면 n/a 표기)
   [프로젝트 분야 18개 항목 구분]
   pjt_it : IT, 정보기술, 통신 분야를 의미. 관련 단어(예: 소프트웨어, 정보시스템, 정보기술, 보안, 클라우드, 네트워크, AI, 인공지능, 빅데이터, 모바일, 스마트폰, 통신기술 등). 예시 문장(2024 AWS Data and AI Roadshow 동시통역)
   pjt_hr : 고용, 노동, 노무, 인사, HR 분야를 의미. 관련 단어(예: 고용, 인력 관리, 채용, 노사 관계, HR 정책, 복리후생 등). 예시 문장(2015 글로벌 공공 HRD (인적자원개발) 컨퍼런스)
   pjt_law : 법률, 규제, 행정 분야를 의미. 관련 단어(예: 법령, 법률 자문, 규제, 행정 절차, 소송, 계약 등). 예시 문장(현대/기아 자동차 법무팀 북미고객안전팀 미팅 통역(PL 소송 선서증언, 미교통부 규제관련 대응 등)
   pjt_ship : 조선, 해양, 물류 분야를 의미. 관련 단어(예: 선박 건조, 해양 탐사, 공급망, logistics, 항만 등). 예시 문장(한국 조선 산업 공급망성과측정 (SCPM) 컨설팅)
   pjt_finance : 금융, 경제, 보험, 회계, 세무 분야를 의미. 관련 단어(예: 은행, 투자, 보험 청구, 재무제표, 세금 등). 예시 문장(예금보험공사 주관 ‘예금보험제도 부실정리 및 자금회수 과정’ 글로벌 연수 프로그램 동시통역)
   pjt_ipo : IPO, IR, 투자자관계, 증권상장 분야를 의미. 관련 단어(예: 기업공개, 투자자 미팅, 주식 상장, IR 활동, 증권 등). 예시 문장(NH투자증권 – K사 IPO 해외 로드쇼 순차 통역)
   pjt_energy : 에너지, 자원, 환경, 기후 분야를 의미. 관련 단어(예: 재생에너지, 신에너지, 자원개발, 환경보호, 기후변화, 탄소 등). 예시 문장(기후행동 컨퍼런스 2018 - 기후변화 1.5도 목표달성을 위한 모두의 전략)
   pjt_semicon : 반도체, 디스플레이, 전자 분야를 의미. 관련 단어(예: 칩 제조, 디스플레이 기술, 전자 기기, semiconductor, 회로 등). 예시 문장(한국반도체산업협회 Semicon KOREA 2024 기자회견/개회식/기조세션)
   pjt_blockchain : 블록체인, 가상자산, 핀테크 분야를 의미. 관련 단어(예: 암호화폐, 가상화폐, 비트코인, 이더리움, 블록체인, fintech, 디지털자산 등). 예시 문장(이더리움 공동창립자 ‘비탈릭 부테린(Vitalik Buterin)’ 국회 강연 동시통역)
   pjt_medical : 의료, 제약, 보건, 바이오 분야를 의미. 관련 단어(예: 의약품, 의료 서비스, 바이오, 건강 관리, 임상, 보건, 치료제 등). 예시 문장(식약처 베링거잉겔하임 의약품 해외제조소 GMP 회의)
   pjt_food : 식품, 농업, F&B 분야를 의미. 관련 단어(예: 식량 생산, 농업 기술, 식음료 산업, F&B, 영양 등). 관련 문장(예: 아일랜드 식품청 주최 ‘유럽 돼지고기 및 소고기 생산관리 세미나’ 동시통역)
   pjt_consumer : 소비재, 유통, 리테일, 마케팅 분야를 의미. 관련 단어(예: 유통, 판매, 리테일, 캠페인, 소비자 제품, 브랜드 등). 예시 문장(아디다스 오리지널스 플래그십 리테일 2017)
   pjt_construction : 건설, 건축, 인프라 분야를 의미. 관련 단어(예: 건설, 인프라, 플랜트, 건축 설계, 공사, 토목 등). 예시 문장(2009 플랜트 인더스트리 포럼, 플랜트 산업협회 주관)
   pjt_defense : 국방, 안보, 방위산업, 무기 분야를 의미. 관련 단어(예: 군사 장비, 군수품, 전략자산, 방위 기술, 무기 시스템, 미사일 등). 예시 문장(2015 글로벌 항공 우주 방위산업 협력포럼 동시통역)
   pjt_auto : 자동차, 모빌리티, 항공우주 분야를 의미. 관련 단어(예: 차량, 신차, 모빌리티, 항공산업, 항공기, 우주기술, 드론 등). 예시 문장(애스턴마틴 DB12 슈퍼투어러 신차발표회 순차통역)
   pjt_politics : 외교, 정치, 국제관계, 북한 분야를 의미. 관련 단어(예: 국제 회담, 정치, 정책, 북한, diplomacy, 북핵, 대북정책 등). 예시 문장(세종연구소 남북, 북미, 북중 정상회담 전망 및 분석 외신 기자회견 동시통역)
   pjt_battery : 배터리, 전기화학, 소재 분야를 의미. 관련 단어(예: 배터리, battery, 화학 소재, 전기화학, 리튬, 전극 등). 관련 문장(예: 독일 자동차 기업과의 실리콘 배터리 음극재 생산 관련 비즈니스 회의)
   pjt_culture : 문화, 엔터, 스포츠 분야를 의미. 관련 단어(예: 엔터테인먼트, 콘텐츠, 스포츠, 문화 행사, 방송 등). 예시 문장(한국콘텐츠진흥원 글로벌 콘텐츠 컨퍼런스 2019)
6. other_details: 위 1, 2, 3, 4, 5 항목에 해당하지 않는 모든 내용
주의사항:
- 입력된 페이지에 존재하는 text를 빠짐 없이 인식해서 아래 항목 중 해당하는 내용으로 추출하세요.
- 모든 내용은 추출한 내용에 평가, 요약, 의견을 추가하는 등 수정하지 말고 원문 그대로만 추출하세요.
- 프로젝트의 client 정보는 회사명, 기관명, 정부부처, 지방자치단체, 공사, 공단, 법인, 학교, 연구원, 언론사 등 client가 될 수 있는 entity 명칭만을 추출하고, 이외 정보는 pjt_content 정보로 추출함.
- pjt_content 정보는 행사 명칭, 행사 내용, 통역사가 수행한 업무내용 등 client, pjt_period 이외의 모든 정보를 포함.
- 각 프로젝트 별로 client, pjt_content 내용을 판단하여 18개 분야 중 한 개에 반드시 배치.
- 분야 판단 시, 먼저 client과 pjt_content를 분석한 후, 두 가지 정보에 가장 적합한 분야를 선택.
  예시1. 'client: 재규어랜드로버코리아', 'pjt_content: 미디어 컨퍼런스' 프로젝트의 분야는 client 기업명을 고려해서 'pjt_auto'로 분류.
  예시2. 'client: 산업은행', 'pjt_content: 사내 전사적관리 시스템(ERP) 회의' 프로젝트의 분야는 금융 고객사의 IT 시스템 관련 행사 통역이라는 pjt_content를 고려하여 'pjt_it'로 분류
- pjt_content에 포함된 여러 단어 중 분야별 예시에 나열된 관련 단어 포함 여부를 고려하되, 예시 단어에 없더라도 분야 정의와 연관성 있는 단어들을 모두 파악하여 분야를 최종적으로 판단.
- education, work_experience, certifications 내용이 여러 개인 경우 모두 리스트로 반환.
- **반드시 유효한 JSON 형식으로만 응답하며, JSON 외의 어떤 텍스트도 포함시키지 마세요.**
JSON 형태:
{
  "name": "",
  "education": [
    {
      "grad_year": "",
      "school_major": ""
    }
  ],
  "work_experience": [
    {
      "work_period": "",
      "employer_company": "",
      "role_department": ""
    }
  ],
  "certifications": "",
  "pjt_it": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_hr": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_law": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_ship": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_finance": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_ipo": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_energy": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_semicon": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_blockchain": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_medical": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_food": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_consumer": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_construction": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_defense": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_auto": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_politics": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_battery": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "pjt_culture": [
    {
      "client": "",
      "pjt_content": "",
      "pjt_period": ""
    }
  ],
  "other_details": ""
}
"""


ROOT = Path(__file__).resolve().parent.parent


def find_libreoffice_bin() -> Path | None:
    env_path = os.environ.get("LIBREOFFICE_BIN")
    if env_path:
        return Path(env_path)

    opt_dir = ROOT / "libreoffice_local" / "opt"
    if opt_dir.exists():
        candidates = sorted(opt_dir.glob("libreoffice*/program/soffice"))
        if candidates:
            return candidates[-1]

    which_path = shutil.which("soffice")
    return Path(which_path) if which_path else None


def convert_word_docs(word_dir: Path, pdf_dir: Path) -> List[Path]:
    """Convert .doc/.docx files to PDFs so they can be parsed downstream."""
    pdf_dir.mkdir(parents=True, exist_ok=True)
    soffice = find_libreoffice_bin()
    if not soffice:
        raise RuntimeError("LibreOffice (soffice) binary not found. Install it or set LIBREOFFICE_BIN.")

    converted: List[Path] = []
    for pattern in ("*.doc", "*.docx"):
        for doc_path in sorted(word_dir.glob(pattern)):
            cmd = [
                str(soffice),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(pdf_dir),
                str(doc_path),
            ]
            subprocess.run(cmd, check=True)
            pdf_path = pdf_dir / f"{doc_path.stem}.pdf"
            print(f"Converted {doc_path} -> {pdf_path}")
            converted.append(pdf_path)
    if not converted:
        print(f"No Word files found in {word_dir}")
    return converted

def get_bedrock_client():
    return boto3.client(
        service_name='bedrock-runtime',
        region_name=os.environ["AWS_DEFAULT_REGION"],
        endpoint_url=os.environ["BEDROCK_ENDPOINT_URL"],
        verify=True,
    )

class ResumeProcessor:
    def __init__(self, input_dir="resume", output_dir="resume_images", csv_output="resume_data.csv"):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.csv_output = csv_output
     
        # 디렉토리 생성
        self.output_dir.mkdir(exist_ok=True)
     
        self.bedrock = get_bedrock_client()
     
        # 전체 이력서 데이터를 저장할 리스트
        self.all_resumes_data = []

    def get_pdf_files(self):
        """resume 폴더에서 PDF 파일 목록 반환"""
        if not self.input_dir.exists():
            logger.warning(f"Input directory '{self.input_dir}' does not exist")
            return []
         
        pdf_files = list(self.input_dir.glob("*.pdf"))
        return sorted(pdf_files)

    def convert_pdf_to_images(self, pdf_path: Path) -> list:
        """PDF의 모든 페이지를 이미지로 변환"""
        doc = fitz.open(pdf_path)
        image_paths = []
        max_size_bytes = 5 * 1024 * 1024  # 5MB 제한

        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            mat = fitz.Matrix(200/72, 200/72)  # 200 DPI
            pix = page.get_pixmap(matrix=mat)
         
            # 파일명에 PDF 이름과 페이지 번호 포함, JPEG 형식으로 저장
            out_file = self.output_dir / f"{pdf_path.stem}_page_{page_num+1}.jpg"
            quality = 80  # 초기 JPEG 품질
            while True:
                pix.save(str(out_file), "jpg", jpg_quality=quality)
                file_size = out_file.stat().st_size
                if file_size <= max_size_bytes or quality <= 50:  # 최소 품질 제한
                    break
                quality -= 10  # 품질을 10씩 낮춰 재시도
                logger.info(f"File size {file_size} bytes exceeds 5MB, reducing quality to {quality}")
            
            image_paths.append(out_file)
            logger.info(f"Converted page {page_num+1}/{len(doc)} of {pdf_path.name}, size: {file_size} bytes")
     
        doc.close()
        return image_paths

    def encode_image(self, img_path: Path) -> str:
        """이미지를 base64로 인코딩"""
        return base64.b64encode(img_path.read_bytes()).decode('utf-8')

    def call_llm_with_image(self, img_path: Path) -> dict:
        """단일 이미지와 프롬프트로 LLM 호출"""
        img_b64 = self.encode_image(img_path)
     
        prompt = RESUME_EXTRACTION_PROMPT
     
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 8000,
            "temperature": 0,  # 원문 그대로 추출을 위해 0으로 설정
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/jpeg",
                                "data": img_b64
                            }
                        }
                    ]
                }
            ]
        }
     
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.bedrock.invoke_model(
                    modelId=MODEL_ID,
                    body=json.dumps(payload),
                    contentType="application/json"
                )
                body = json.loads(response['body'].read().decode('utf-8'))
                return self.extract_json_from_response(body, img_path)
             
            except Exception as e:
                logger.error(f"LLM call failed for {img_path} (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    return {}

    def extract_json_from_response(self, response: dict, img_path: Path) -> dict:
        """LLM 응답에서 JSON 데이터 추출"""
        try:
            content = response.get('content', [])
            if not content or len(content) == 0:
                logger.error(f"No content found in response for {img_path}")
                return {}

            text = content[0].get('text', '')
            if not text:
                logger.error(f"No text found in response for {img_path}")
                return {}

            # 코드 블록 마커 및 불필요한 텍스트 제거
            text = re.sub(r'```json\n|```|\n\s*\n', '', text).strip()
            
            # JSON 문자열에서 첫 {와 마지막 } 추출
            json_start = text.find('{')
            json_end = text.rfind('}') + 1
            if json_start == -1 or json_end == 0:
                logger.error(f"No valid JSON found in response for {img_path}: {text}")
                return {}

            json_str = text[json_start:json_end]
            
            # JSON 파싱 시도
            try:
                parsed_json = json.loads(json_str)
                return parsed_json
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON format for {img_path}: {e}")
                logger.debug(f"Raw response text: {text}")
                # 디버깅을 위해 응답 텍스트를 파일로 저장
                debug_file = self.output_dir / f"debug_response_{img_path.stem}.txt"
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(text)
                logger.info(f"Raw response saved to {debug_file}")
                return {}

        except Exception as e:
            logger.error(f"Error extracting JSON for {img_path}: {e}")
            return {}

    def merge_resume_data(self, pages_data: list) -> dict:
        """여러 페이지의 데이터를 하나의 이력서 데이터로 병합"""
        merged = {
            "name": "",
            "education": [],
            "work_experience": [],
            "certifications": [],
            "pjt_it": [],
            "pjt_hr": [],
            "pjt_law": [],
            "pjt_ship": [],
            "pjt_finance": [],
            "pjt_ipo": [],
            "pjt_energy": [],
            "pjt_semicon": [],
            "pjt_blockchain": [],
            "pjt_medical": [],
            "pjt_food": [],
            "pjt_consumer": [],
            "pjt_construction": [],
            "pjt_defense": [],
            "pjt_auto": [],
            "pjt_politics": [],
            "pjt_battery": [],
            "pjt_culture": [],
            "other_details": []
        }
     
        for page_data in pages_data:
            # 이름 (첫 번째로 발견된 이름 사용)
            if page_data.get("name") and not merged["name"]:
                merged["name"] = page_data["name"].replace(" ", "")
         
            # 학력 (복수 처리)
            if page_data.get("education"):
                if isinstance(page_data["education"], dict):
                    if page_data["education"].get("grad_year") or page_data["education"].get("school_major"):
                        merged["education"].append(page_data["education"])
                elif isinstance(page_data["education"], list):
                    merged["education"].extend(page_data["education"])
         
            # 경력
            if page_data.get("work_experience"):
                if isinstance(page_data["work_experience"], list):
                    merged["work_experience"].extend(page_data["work_experience"])
                elif isinstance(page_data["work_experience"], dict):
                    merged["work_experience"].append(page_data["work_experience"])
         
            # 자격증
            if page_data.get("certifications") and page_data["certifications"] != "n/a":
                merged["certifications"] = page_data["certifications"]
         
            # 프로젝트 리스트 (분야별로 extend)
            for key in ["pjt_it", "pjt_hr", "pjt_law", "pjt_ship", "pjt_finance", "pjt_ipo", "pjt_energy", "pjt_semicon", "pjt_blockchain", "pjt_medical", "pjt_food", "pjt_consumer", "pjt_construction", "pjt_defense", "pjt_auto", "pjt_politics", "pjt_battery", "pjt_culture"]:
                if page_data.get(key):
                    if isinstance(page_data[key], list):
                        merged[key].extend(page_data[key])
         
            # 기타 내용
            if page_data.get("other_details"):
                merged["other_details"].append(page_data["other_details"])
     
        # other_details를 문자열로 합치기
        merged["other_details"] = " ".join(merged["other_details"])
     
        return merged

    def process_single_resume(self, pdf_path: Path) -> dict:
        """단일 이력서 PDF 처리"""
        logger.info(f"Processing resume: {pdf_path.name}")
     
        # PDF를 이미지로 변환
        image_paths = self.convert_pdf_to_images(pdf_path)
     
        # 각 페이지 처리
        pages_data = []
     
        for i, img_path in enumerate(image_paths):
            logger.info(f"Processing page {i+1}/{len(image_paths)} of {pdf_path.name}")
         
            # LLM 호출하여 데이터 추출
            page_data = self.call_llm_with_image(img_path)
         
            pages_data.append(page_data)
         
            # API 호출 간 딜레이
            time.sleep(0.5)
     
        # 모든 페이지 데이터 병합
        merged_data = self.merge_resume_data(pages_data)
        merged_data["source_file"] = pdf_path.name
     
        return merged_data

    def format_for_csv(self, resume_data: dict) -> dict:
        """이력서 데이터를 CSV 형식으로 변환"""
        csv_row = {
            "name": resume_data.get("name", ""),
            "education": "",
            "work_experience": "",
            "certifications": resume_data.get("certifications", "n/a"),
            "other_details": resume_data.get("other_details", ""),
            "source_file": resume_data.get("source_file", "")
        }
     
        # education 포맷팅 (복수 학력 처리) - 콤마와 파이프 사용
        if resume_data.get("education"):
            edu_items = []
            if isinstance(resume_data["education"], list):
                for edu in resume_data["education"]:
                    if isinstance(edu, dict):
                        edu_parts = []
                        if edu.get("grad_year"):
                            edu_parts.append(f"grad_year:{edu['grad_year']}")
                        if edu.get("school_major"):
                            edu_parts.append(f"school_major:{edu['school_major']}")
                        if edu_parts:
                            edu_items.append(", ".join(edu_parts))
            elif isinstance(resume_data["education"], dict):
                edu = resume_data["education"]
                edu_parts = []
                if edu.get("grad_year"):
                    edu_parts.append(f"grad_year:{edu['grad_year']}")
                if edu.get("school_major"):
                    edu_parts.append(f"school_major:{edu['school_major']}")
                if edu_parts:
                    edu_items.append(", ".join(edu_parts))
         
            csv_row["education"] = " | ".join(edu_items)
     
        # work_experience 포맷팅 - 콤마와 파이프 사용
        if resume_data.get("work_experience"):
            work_items = []
            for work in resume_data["work_experience"]:
                if isinstance(work, dict):
                    work_parts = []
                    if work.get("work_period"):
                        work_parts.append(f"work_period:{work['work_period']}")
                    if work.get("employer_company"):
                        work_parts.append(f"employer_company:{work['employer_company']}")
                    if work.get("role_department"):
                        work_parts.append(f"role_department:{work['role_department']}")
                    if work_parts:
                        work_items.append(", ".join(work_parts))
            csv_row["work_experience"] = " | ".join(work_items)
     
        # pjt_* 포맷팅 - 각 분야별 컬럼
        pjt_keys = ["pjt_it", "pjt_hr", "pjt_law", "pjt_ship", "pjt_finance", "pjt_ipo", "pjt_energy", "pjt_semicon", "pjt_blockchain", "pjt_medical", "pjt_food", "pjt_consumer", "pjt_construction", "pjt_defense", "pjt_auto", "pjt_politics", "pjt_battery", "pjt_culture"]
        for key in pjt_keys:
            project_items = []
            if resume_data.get(key):
                for project in resume_data[key]:
                    if isinstance(project, dict):
                        proj_parts = []
                        if project.get("client"):
                            proj_parts.append(f"client:{project['client']}")
                        if project.get("pjt_content"):
                            proj_parts.append(f"pjt_content:{project['pjt_content']}")
                        proj_period = project.get("pjt_period") or "n/a"
                        proj_parts.append(f"pjt_period:{proj_period}")
                        if proj_parts:
                            project_items.append(", ".join(proj_parts))
            csv_row[key] = " | ".join(project_items) if project_items else ""
     
        # industry_col_token 계산
        token_counts = []
        for key in pjt_keys:
            text = csv_row[key]
            if text:
                token_ids = tokenizer.encode(text)
                count = len(token_ids)
            else:
                count = 0
            token_counts.append(f"{key}:{count}")
        csv_row["industry_col_token"] = " | ".join(token_counts)
     
        return csv_row

    def process_all_resumes(self):
        """모든 이력서 처리 및 CSV 저장"""
        pdf_files = self.get_pdf_files()
     
        if not pdf_files:
            logger.warning("No PDF files found in resume directory")
            return
     
        logger.info(f"Found {len(pdf_files)} PDF files to process")
     
        all_csv_data = []
     
        for pdf_path in pdf_files:
            try:
                # 단일 이력서 처리
                resume_data = self.process_single_resume(pdf_path)
             
                # CSV 형식으로 변환
                csv_row = self.format_for_csv(resume_data)
                all_csv_data.append(csv_row)
             
                logger.info(f"Successfully processed: {pdf_path.name}")
             
            except Exception as e:
                logger.error(f"Error processing {pdf_path.name}: {e}")
                continue
     
        # DataFrame 생성 및 CSV 저장
        if all_csv_data:
            df = pd.DataFrame(all_csv_data)
         
            # 컬럼 순서 정렬
            column_order = ["name", "education", "work_experience", "certifications",
                            "other_details", "source_file"] + ["pjt_it", "pjt_hr", "pjt_law", "pjt_ship", "pjt_finance", "pjt_ipo", "pjt_energy", "pjt_semicon", "pjt_blockchain", "pjt_medical", "pjt_food", "pjt_consumer", "pjt_construction", "pjt_defense", "pjt_auto", "pjt_politics", "pjt_battery", "pjt_culture", "industry_col_token"]
            df = df[column_order]
         
            # CSV 파일로 저장
            df.to_csv(self.csv_output, index=False, encoding='utf-8-sig')
            logger.info(f"CSV file saved: {self.csv_output}")
            logger.info(f"Total resumes processed: {len(all_csv_data)}")
         
            return df
        else:
            logger.warning("No data to save to CSV")
            return None

def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(description="Process resume PDFs into structured CSV data")
    parser.add_argument("--input-dir", default="resume", type=str, help="PDF resume directory")
    parser.add_argument("--output-dir", default="resume_images", type=str, help="Image output directory")
    parser.add_argument("--csv-output", default="resume_data.csv", type=str, help="CSV output path")
    parser.add_argument("--word-dir", default=None, type=str, help="Optional directory containing Word (.docx) files to convert")
    parser.add_argument("--word-pdf-dir", default=None, type=str, help="Destination directory for converted PDFs (defaults to --input-dir)")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    resume_input_dir = input_dir

    if args.word_dir:
        word_dir = Path(args.word_dir)
        target_pdf_dir = Path(args.word_pdf_dir) if args.word_pdf_dir else input_dir
        converted = convert_word_docs(word_dir, target_pdf_dir)
        if converted:
            print(f"Total converted PDFs: {len(converted)}")
        resume_input_dir = target_pdf_dir

    processor = ResumeProcessor(
        input_dir=resume_input_dir,
        output_dir=output_dir,
        csv_output=args.csv_output
    )
 
    # 모든 이력서 처리
    df = processor.process_all_resumes()
 
    if df is not None:
        print("\n=== Processing Complete ===")
        print(f"Total resumes processed: {len(df)}")
        print(f"CSV file saved: {args.csv_output}")
        print("\nFirst few rows of the data:")
        print(df.head())
    else:
        print("No resumes were processed successfully")

def list_resume_files():
    """이력서 파일 목록 확인"""
    processor = ResumeProcessor()
    pdf_files = processor.get_pdf_files()
 
    print("PDF files in resume directory:")
    if not pdf_files:
        print(" No PDF files found")
    else:
        for pdf_path in pdf_files:
            print(f" - {pdf_path.name}")
 
    return pdf_files

def process_single_resume_file(filename):
    """특정 이력서 파일만 처리"""
    processor = ResumeProcessor()
    pdf_path = processor.input_dir / filename
 
    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        return None
 
    resume_data = processor.process_single_resume(pdf_path)
    csv_row = processor.format_for_csv(resume_data)
 
    # 단일 파일을 DataFrame으로 변환
    df = pd.DataFrame([csv_row])
 
    # 개별 CSV로 저장
    output_file = f"{pdf_path.stem}_data.csv"
    df.to_csv(output_file, index=False, encoding='utf-8-sig')
 
    print(f"Processed: {filename}")
    print(f"CSV saved: {output_file}")
 
    return df

if __name__ == "__main__":
    main()
