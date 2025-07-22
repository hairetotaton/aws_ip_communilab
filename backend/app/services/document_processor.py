"""
통합 문서 처리기 - 은행 및 보험 문서 자동 처리
POC 수준 구현 (Proof of Concept)
"""
import os
import json
import argparse
import logging
from pathlib import Path
from bank_processor import BankDocumentProcessor
from insurance_processor import InsuranceDocumentProcessor

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """통합 문서 처리기"""
    
    def __init__(self):
        self.bank_processor = BankDocumentProcessor()
        self.insurance_processor = InsuranceDocumentProcessor()
    
    def process_bank_documents(self, filename=None):
        """은행 문서 처리 (잔액증명서 + 거래내역서)"""
        logger.info("=== 은행 문서 처리 시작 ===")
        
        if filename:
            # 특정 파일 처리
            file_path = self.bank_processor.input_dir / filename
            if not file_path.exists():
                logger.error(f"파일을 찾을 수 없습니다: {file_path}")
                return None
            result = self.bank_processor.process_single_file(file_path)
        else:
            # 모든 파일 처리
            result = self.bank_processor.process_all_files()
        
        # 결과 출력
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return result
    
    def process_insurance_documents(self, filename=None):
        """보험 문서 처리 (보험료 납입증명서)"""
        logger.info("=== 보험 문서 처리 시작 ===")
        
        if filename:
            # 특정 파일 처리
            file_path = self.insurance_processor.input_dir / filename
            if not file_path.exists():
                logger.error(f"파일을 찾을 수 없습니다: {file_path}")
                return None
            result = self.insurance_processor.process_single_file(file_path)
        else:
            # 모든 파일 처리
            result = self.insurance_processor.process_all_files()
        
        # 결과 출력
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return result
    
    def list_available_files(self):
        """사용 가능한 파일 목록 표시"""
        logger.info("=== 사용 가능한 파일 목록 ===")
        
        # 은행 문서 처리기의 파일 목록
        bank_files = self.bank_processor.get_available_files()
        
        print("\n사용 가능한 파일:")
        if not bank_files:
            print("  파일이 없습니다. 'scard_images' 폴더에 파일을 추가해주세요.")
        else:
            for file_path in bank_files:
                print(f"  - {file_path.name}")
        
        return bank_files
    
    def auto_detect_and_process(self, filename):
        """파일명을 기반으로 문서 유형을 자동 감지하여 처리"""
        logger.info(f"=== 문서 유형 자동 감지: {filename} ===")
        
        # 파일명에 포함된 키워드로 문서 유형 감지
        filename_lower = filename.lower()
        
        if any(keyword in filename_lower for keyword in ['보험', 'insurance', '납입']):
            logger.info("보험 문서로 감지됨")
            return self.process_insurance_documents(filename)
        elif any(keyword in filename_lower for keyword in ['잔고', '거래', 'bank', '잔액']):
            logger.info("은행 문서로 감지됨")
            return self.process_bank_documents(filename)
        else:
            # 기본적으로 은행 문서로 처리
            logger.info("문서 유형을 감지할 수 없어 은행 문서로 처리합니다")
            return self.process_bank_documents(filename)


def main():
    """메인 실행 함수"""
    parser = argparse.ArgumentParser(description='금융 문서 자동 처리 시스템 (POC)')
    parser.add_argument('--type', choices=['bank', 'insurance', 'auto'], default='auto',
                        help='처리할 문서 유형 (bank: 은행, insurance: 보험, auto: 자동감지)')
    parser.add_argument('--file', type=str, help='처리할 특정 파일명')
    parser.add_argument('--list', action='store_true', help='사용 가능한 파일 목록 표시')
    
    args = parser.parse_args()
    
    # 프로세서 초기화
    processor = DocumentProcessor()
    
    # 파일 목록 표시
    if args.list:
        processor.list_available_files()
        return
    
    # 문서 처리
    if args.type == 'bank':
        processor.process_bank_documents(args.file)
    elif args.type == 'insurance':
        processor.process_insurance_documents(args.file)
    elif args.type == 'auto':
        if args.file:
            processor.auto_detect_and_process(args.file)
        else:
            # 파일명이 없으면 모든 파일을 자동 감지하여 처리
            files = processor.list_available_files()
            for file_path in files:
                processor.auto_detect_and_process(file_path.name)
                print("\n" + "="*80 + "\n")


# Jupyter Notebook에서 사용하기 위한 편의 함수들
def process_all_bank_documents():
    """모든 은행 문서 처리"""
    processor = DocumentProcessor()
    return processor.process_bank_documents()


def process_all_insurance_documents():
    """모든 보험 문서 처리"""
    processor = DocumentProcessor()
    return processor.process_insurance_documents()


def process_specific_document(filename, doc_type='auto'):
    """특정 문서 처리
    
    Args:
        filename: 파일명
        doc_type: 'bank', 'insurance', 또는 'auto' (자동 감지)
    """
    processor = DocumentProcessor()
    
    if doc_type == 'bank':
        return processor.process_bank_documents(filename)
    elif doc_type == 'insurance':
        return processor.process_insurance_documents(filename)
    else:
        return processor.auto_detect_and_process(filename)


def list_available_files():
    """사용 가능한 파일 목록 반환"""
    processor = DocumentProcessor()
    return processor.list_available_files()


if __name__ == "__main__":
    main()