"""
Bank Document Processor - 은행 문서 처리기
잔액증명서 및 거래내역서 처리
"""
import json
import pandas as pd
from pathlib import Path
import logging
import time
from datetime import datetime
from .base_processor import BaseDocumentProcessor

logger = logging.getLogger(__name__)

# 기존 프롬프트 그대로 사용

# 잔액증명서 처리용 프롬프트
BALANCE_CERT_PROMPT = """
입력된 이미지는 은행 잔액증명서이다.
아래 여섯 가지 항목의 내용을 추출해서 JSON 형태로 반환해줘.

증빙유형 : "잔액증명서"로 표기
예금주명 : 이미지에서 '귀하', '님' 단어의 앞에 있는 사람의 이름 또는 '예탁자', '예금주', '예금주명' 다음에 나오는 사람의 이름을 표기
예금잔액 : 추출된 내용을 표기
발행일자 : 추출된 내용을 표기
은행명칭 : 추출된 내용을 표기
지급제한 문구 : 아래 지침에 따라 내용을 파악하여 기재
 - 지침1. 잔액증명서 text에 예금 지급 제한, 예금의 담보제공 사실 등이 존재한다는 표현이 있으면 '지급제한 있음' 표기.
 - 지침2. 그런 내용을 기재하는 항목 자체가 존재하지 않거나, 지급제한 내용이 없다고 명시되어 있을 경우 '없음' 표기

JSON 형태로 반환:
{
  "증빙유형": "잔액증명서",
  "예금주명": "",
  "예금잔액": "추출된 내용",
  "발행일자": "추출된 내용",
  "은행명칭": "추출된 내용",
  "지급제한 문구": "없음 또는 지급제한 있음"
}
"""

# 거래내역서 Raw 데이터 추출용 프롬프트
TRANSACTION_RAW_PROMPT = """
입력된 이미지들은 은행 거래내역서이다.
모든 거래내역을 시간순으로 정확히 추출해서 JSON 형태로 반환해줘.

중요한 점:
1. 모든 거래 건별로 날짜, 시간, 거래 내용, 잔액을 추출
2. 가장 최근 거래가 먼저 나오는 내림차순 정렬이므로 이를 고려하여 추출
3. 거래기간도 함께 추출 (첫 페이지에 기재된 기간)
4. 잔액은 숫자만 추출하고 단위(원)는 제외
5. 시간은 반드시 HH:MM 형태로 추출 (예: 14:30, 09:15)

JSON 형태로 반환:
{
  "거래기간": "2025-02-05 ~ 2025-07-05",
  "거래내역": [
    {
      "날짜": "2025-07-05",
      "시간": "14:30",
      "거래내용": "ATM출금",
      "잔액": "1500000"
    },
    {
      "날짜": "2025-07-04",
      "시간": "09:15",
      "거래내용": "급여입금",
      "잔액": "1550000"
    }
  ]
}
"""


class BankDocumentProcessor(BaseDocumentProcessor):
    """은행 문서 처리기 - 잔액증명서 및 거래내역서"""
    
    def __init__(self, input_dir="scard_images", output_dir="converted_images", csv_dir="bank_transaction_csv"):
        super().__init__(input_dir, output_dir)
        self.csv_dir = Path(csv_dir)
        self.csv_dir.mkdir(exist_ok=True)

    def separate_balance_cert_and_transactions(self, img_paths: list) -> tuple:
        """잔액증명서(1장)와 거래내역서(나머지)를 분리"""
        balance_cert_img = img_paths[0] if img_paths else None
        transaction_imgs = img_paths[1:] if len(img_paths) > 1 else []
        return balance_cert_img, transaction_imgs

    def process_balance_certificate(self, img_path: Path) -> dict:
        """잔액증명서 처리"""
        try:
            img_b64 = self.encode_image(img_path)
            media_type = f"image/{img_path.suffix.lower().lstrip('.')}"
            images_data = [{"data": img_b64, "media_type": media_type}]
            
            logger.info(f"Processing balance certificate: {img_path}")
            response = self.call_llm_with_images(images_data, BALANCE_CERT_PROMPT)
            return self.extract_json_from_response(response)
            
        except Exception as e:
            logger.error(f"Error processing balance certificate: {e}")
            return {"error": str(e)}

    def process_transaction_history_raw(self, img_paths: list) -> dict:
        """거래내역서 Raw 데이터 추출"""
        try:
            if len(img_paths) > 2:
                logger.info(f"Processing {len(img_paths)} pages in batches for better reliability")
                all_transactions = []
                거래기간 = ""
                
                # 첫 페이지 처리 (거래기간 추출)
                first_page_data = self._process_single_transaction_page([img_paths[0]])
                거래기간 = first_page_data.get("거래기간", "")
                if "거래내역" in first_page_data:
                    all_transactions.extend(first_page_data["거래내역"])
                
                # 나머지 페이지 처리
                for i in range(1, len(img_paths)):
                    logger.info(f"Processing transaction page {i+1}/{len(img_paths)}")
                    page_data = self._process_single_transaction_page([img_paths[i]])
                    if "거래내역" in page_data:
                        all_transactions.extend(page_data["거래내역"])
                    time.sleep(1)  # API 호출 간격
                
                return {
                    "거래기간": 거래기간,
                    "거래내역": all_transactions
                }
            else:
                return self._process_single_transaction_page(img_paths)
                
        except Exception as e:
            logger.error(f"Error processing transaction history: {e}")
            return {"error": str(e)}

    def _process_single_transaction_page(self, img_paths: list) -> dict:
        """단일 거래내역 페이지 처리"""
        images_data = []
        for img_path in img_paths:
            img_b64 = self.encode_image(img_path)
            media_type = f"image/{img_path.suffix.lower().lstrip('.')}"
            images_data.append({"data": img_b64, "media_type": media_type})
        
        response = self.call_llm_with_images(images_data, TRANSACTION_RAW_PROMPT)
        return self.extract_json_from_response(response)

    def save_transaction_data_to_csv(self, transaction_data: dict, file_name: str) -> Path:
        """거래내역 데이터를 CSV 파일로 저장"""
        try:
            if "거래내역" not in transaction_data:
                logger.warning("No transaction data found")
                return None
            
            df = pd.DataFrame(transaction_data["거래내역"])
            csv_path = self.csv_dir / f"{file_name}_transactions.csv"
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
            logger.info(f"Transaction data saved to: {csv_path}")
            return csv_path
            
        except Exception as e:
            logger.error(f"Error saving transaction data: {e}")
            return None

    def calculate_monthly_balances_improved(self, csv_path: Path, issue_date_str: str = None) -> dict:
        """CSV 파일에서 개선된 월별 마지막 잔액 계산"""
        try:
            if not csv_path or not csv_path.exists():
                return {"error": "CSV file not found"}
            
            # CSV 파일 읽기
            df = pd.read_csv(csv_path)
            
            # 디버깅: 데이터 확인
            logger.info(f"CSV columns: {df.columns.tolist()}")
            logger.info(f"First few rows:\n{df.head()}")
            
            # 날짜 컬럼을 datetime으로 변환
            df['날짜'] = pd.to_datetime(df['날짜'])
            
            # 시간 컬럼 처리 - 잘못된 값들을 처리
            def parse_time_safely(time_str):
                try:
                    if pd.isna(time_str):
                        return None
                    
                    time_str = str(time_str).strip()
                    
                    # 빈 값이나 잘못된 값 처리
                    if not time_str or time_str == '' or time_str == 'nan':
                        return None
                    
                    # ":02" 같은 잘못된 형식 처리
                    if time_str.startswith(':') or len(time_str) <= 3:
                        return None
                    
                    # 정상적인 시간 형식인지 확인 (HH:MM 또는 H:MM)
                    if ':' in time_str:
                        parts = time_str.split(':')
                        if len(parts) == 2:
                            hour, minute = parts
                            # 숫자인지 확인
                            if hour.isdigit() and minute.isdigit():
                                return pd.to_datetime(time_str, format='%H:%M').time()
                    
                    return None
                    
                except Exception as e:
                    logger.warning(f"Error parsing time '{time_str}': {e}")
                    return None
            
            # 시간 컬럼에 안전한 파싱 적용
            df['시간_parsed'] = df['시간'].apply(parse_time_safely)
            
            # 유효한 시간이 있는 행만 필터링
            df_valid = df[df['시간_parsed'].notna()].copy()
            
            # 시간이 없는 행들은 00:00으로 처리
            df_invalid = df[df['시간_parsed'].isna()].copy()
            if not df_invalid.empty:
                df_invalid['시간_parsed'] = pd.to_datetime('00:00', format='%H:%M').time()
            
            # 유효한 데이터와 무효한 데이터 합치기
            df_processed = pd.concat([df_valid, df_invalid], ignore_index=True)
            
            # 날짜와 시간을 합쳐서 datetime 컬럼 생성
            df_processed['datetime'] = pd.to_datetime(
                df_processed['날짜'].astype(str) + ' ' + 
                df_processed['시간_parsed'].astype(str)
            )
            
            # 날짜별, 시간별 내림차순 정렬 (최신 거래가 먼저)
            df_sorted = df_processed.sort_values(['날짜', '시간_parsed'], ascending=[False, False])
            
            # 년-월 컬럼 생성
            df_sorted['year_month'] = df_sorted['날짜'].dt.to_period('M')
            
            # 각 월의 마지막 거래 (날짜, 시간 기준으로 가장 늦은 거래)
            monthly_last_transactions = df_sorted.groupby('year_month').first()
            
            # 전체 기간 범위 확인
            start_period = df_sorted['year_month'].min()
            end_period = df_sorted['year_month'].max()
            
            # 전체 월 범위 생성
            all_months = pd.period_range(start=start_period, end=end_period, freq='M')
            
            # 월별 잔액 딕셔너리 생성
            monthly_balances = {}
            for month in all_months:
                if month in monthly_last_transactions.index:
                    # 거래가 있는 월
                    balance = monthly_last_transactions.loc[month, '잔액']
                    monthly_balances[str(month)] = balance
                else:
                    # 거래가 없는 월 - 직전월 잔액 사용
                    prev_month_keys = [k for k in monthly_balances.keys() if k < str(month)]
                    if prev_month_keys:
                        prev_balance = monthly_balances[max(prev_month_keys)]
                        monthly_balances[str(month)] = prev_balance
            
            # 발행일자 기준으로 계산할 기간 결정
            if issue_date_str:
                try:
                    # 발행일자 파싱 (다양한 형식 지원)
                    import re
                    cleaned_date_str = re.sub(r'[년월일\s.]+', '-', issue_date_str).strip('-')
                    issue_date = pd.to_datetime(cleaned_date_str)
                    
                    # 발행일의 직전 월까지만 포함
                    issue_period = issue_date.to_period('M')
                    last_month_to_include = issue_period - 1
                    
                    # 결과에 포함할 기간 필터링
                    target_periods = [p for p in all_months if p <= last_month_to_include]
                except Exception as e:
                    logger.warning(f"Failed to parse issue date '{issue_date_str}': {e}")
                    # 파싱 실패 시 기존 방식 (마지막 월 제외)
                    periods_list = list(all_months)
                    if len(periods_list) > 1:
                        target_periods = periods_list[:-1]
                    else:
                        target_periods = periods_list
            else:
                # 발행일자가 없으면 기존 방식 (마지막 월 제외)
                periods_list = list(all_months)
                if len(periods_list) > 1:
                    target_periods = periods_list[:-1]
                else:
                    target_periods = periods_list
            
            final_result = {}
            for period in target_periods:
                period_str = str(period)
                if period_str in monthly_balances:
                    balance_value = monthly_balances[period_str]
                    # 월 이름 변환 (예: 2025-01 -> 1월)
                    month_num = period.month
                    month_name = f"{month_num}월"
                    
                    # 잔액에 "원" 단위 추가
                    try:
                        # 문자열에서 숫자만 추출
                        balance_str = str(balance_value).replace(",", "").replace("원", "")
                        balance_num = int(balance_str)
                        final_result[month_name] = f"{balance_num:,}원"
                    except:
                        final_result[month_name] = f"{balance_value}원"
            
            return final_result
            
        except Exception as e:
            logger.error(f"Error calculating monthly balances: {e}")
            return {"error": str(e)}

    def process_single_file(self, file_path: Path) -> dict:
        """단일 파일 처리하여 최종 JSON 형태로 반환"""
        try:
            # 이미지 준비
            img_paths = self.prepare_all_images(file_path)
            
            # 잔액증명서와 거래내역서 분리
            balance_cert_img, transaction_imgs = self.separate_balance_cert_and_transactions(img_paths)
            
            result = {
                "file_name": file_path.name,
                "total_pages": len(img_paths),
                "extracted_data": {},
                "status": "success"
            }
            
            # 잔액증명서 처리
            if balance_cert_img:
                balance_cert_data = self.process_balance_certificate(balance_cert_img)
                result["extracted_data"]["잔액증명서"] = balance_cert_data
            
            # 거래내역서 처리
            if transaction_imgs:
                # Raw 거래내역 추출
                transaction_raw_data = self.process_transaction_history_raw(transaction_imgs)
                
                # CSV 파일로 저장
                csv_path = self.save_transaction_data_to_csv(transaction_raw_data, file_path.stem)
                
                if csv_path:
                    # 잔액증명서에서 발행일자 가져오기
                    issue_date_str = None
                    if balance_cert_img and "잔액증명서" in result["extracted_data"]:
                        issue_date_str = result["extracted_data"]["잔액증명서"].get("발행일자")
                    
                    # 개선된 월별 마지막 잔액 계산 (발행일자 기준)
                    monthly_balances = self.calculate_monthly_balances_improved(csv_path, issue_date_str)
                    
                    거래기간 = transaction_raw_data.get("거래기간", "")
                    result["extracted_data"]["거래내역서"] = {
                        "증빙유형": "거래내역서",
                        "거래기간": 거래기간,
                        "월말잔액": monthly_balances
                    }
                else:
                    result["extracted_data"]["거래내역서"] = {
                        "증빙유형": "거래내역서",
                        "error": "CSV 파일 저장 실패"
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
        """모든 파일 처리"""
        files = self.get_available_files()
        
        if not files:
            logger.warning("No supported files found in scard_images directory")
            return []
        
        results = []
        for file_path in files:
            logger.info(f"Processing file: {file_path}")
            result = self.process_single_file(file_path)
            results.append(result)
        
        return results