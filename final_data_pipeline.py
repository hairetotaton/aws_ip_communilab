
import pandas as pd
import numpy as np
import uuid
import re
import time

# ====================================================================
# --- 설정 (Configuration) ---
# ====================================================================

# 입력 및 출력 파일 경로
INPUT_CSV_PATH = 'Final_Structured_Translators.csv'
OUTPUT_INTERPRETERS_PATH = 'interpreters.csv'
OUTPUT_CHUNKS_PATH = 'interpreter_chunks.csv'

# 청킹 관련 설정
MAX_CHARS_PER_CHUNK = 6000
CHUNK_OVERLAP = 200

# 표준 산업 분야 목록
INDUSTRY_LIST = [
    "IT/기술/통신", "노동/노무/인사/HR", "법률/규제/행정", "조선/해양/물류",
    "금융/경제/보험/회계/세무", "IPO/IR/투자자관계/증권상장", "에너지/자원/환경/기후",
    "반도체/디스플레이/전자", "블록체인/가상자산/핀테크", "의료/제약/보건/바이오",
    "식품/농업/F&B", "소비재/유통/리테일/마케팅", "건설/건축/인프라",
    "국방/안보/방위산업/무기", "자동차/모빌리티/항공우주", "외교/정치/국제관계/북한",
    "배터리/전기화학/소재", "문화/엔터/미디어/스포츠"
]

# 원본 pjt_* 컬럼명과 표준 산업 분야의 확정된 매핑
PJT_COLUMN_MAPPING = {
    'pjt_it': 'IT/기술/통신', 'pjt_hr': '노동/노무/인사/HR', 'pjt_law': '법률/규제/행정',
    'pjt_ship': '조선/해양/물류', 'pjt_finance': '금융/경제/보험/회계/세무', 'pjt_ipo': 'IPO/IR/투자자관계/증권상장',
    'pjt_energy': '에너지/자원/환경/기후', 'pjt_semicon': '반도체/디스플레이/전자', 'pjt_blockchain': '블록체인/가상자산/핀테크',
    'pjt_medical': '의료/제약/보건/바이오', 'pjt_food': '식품/농업/F&B', 'pjt_consumer': '소비재/유통/리테일/마케팅',
    'pjt_construction': '건설/건축/인프라', 'pjt_defense': '국방/안보/방위산업/무기', 'pjt_auto': '자동차/모빌리티/항공우주',
    'pjt_politics': '외교/정치/국제관계/북한', 'pjt_battery': '배터리/전기화학/소재', 'pjt_culture': '문화/엔터/미디어/스포츠'
}

# 평점 변환 매핑
RATING_MAPPING = {'상': 1.0, '중': 0.6, '하': 0.3}


# ====================================================================
# --- 핵심 함수 정의 (Core Functions) ---
# ====================================================================

def robust_text_splitter(text, max_chars, overlap):
    """강화된 계층적 텍스트 분할 함수"""
    if not isinstance(text, str) or len(text) <= max_chars:
        return [text]

    paragraphs = text.split('\n\n')
    final_chunks = []
    for paragraph in paragraphs:
        if not paragraph.strip():
            continue
        if len(paragraph) <= max_chars:
            final_chunks.append(paragraph)
        else:
            start = 0
            while start < len(paragraph):
                end = start + max_chars
                final_chunks.append(paragraph[start:end])
                start += max_chars - overlap
    return final_chunks

def create_structured_data(df):
    """메타데이터와 청크 데이터프레임을 생성"""
    interpreters_data = []
    chunks_data = []

    for _, row in df.iterrows():
        talent_id = row.get('Talent_ID')
        if pd.isna(talent_id): continue

        # --- interpreters.csv 데이터 생성 ---
        specializations = []
        for pjt_col, industry_name in PJT_COLUMN_MAPPING.items():
            if pd.notna(row.get(pjt_col)) and row.get(pjt_col) != 0:
                if industry_name not in specializations:
                    specializations.append(industry_name)
        
        tags = row.get('Specialization_Tags', '')
        if pd.notna(tags):
            cleaned_tags = [tag.strip() for tag in tags.split(',')]
            for tag in cleaned_tags:
                for industry in INDUSTRY_LIST:
                    if tag in industry and industry not in specializations:
                        specializations.append(industry)

        has_cert = pd.notna(row.get('Has_Certificate'))
        has_lec = str(row.get('Has_Lecture_Exp')).strip().lower() == 'true'

        interpreters_data.append({
            'talent_id': talent_id,
            'name': row.get('name') if pd.notna(row.get('name')) else row.get('Name'),
            'languag':'EN',
            'school':row.get('School'),            
            'average_client_rating': RATING_MAPPING.get(row.get('Client_Feedback_Rating')),
            'average_comlab_rating': RATING_MAPPING.get(row.get('Comlab_Feedback_Rating')),
            'primary_specializations': ','.join(specializations),
            'has_certificate': has_cert,
            'has_lecture_exp': has_lec
        })

        # --- interpreter_chunks.csv 데이터 생성 ---
        text_sources = {
            'work_experience': ('WORK_HISTORY', 'main'),
            'other_details': ('OTHER_DETAILS', 'main'),
            'Client_Feedback_Text': ('CLIENT_FEEDBACK', 'general'),
            'Comlab_Feedback_Text': ('COMLAB_FEEDBACK', 'general')
        }

        for col, (source_type, context) in text_sources.items():
            text = row.get(col)
            if pd.notna(text) and text.strip():
                sub_chunks = robust_text_splitter(text, MAX_CHARS_PER_CHUNK, CHUNK_OVERLAP)
                for sub_chunk in sub_chunks:
                    if sub_chunk.strip():
                        chunks_data.append({
                            'chunk_id': str(uuid.uuid4()), 'talent_id': talent_id,
                            'source_type': source_type, 'source_context': context,
                            'text_chunk': sub_chunk.strip()
                        })

        for pjt_col, industry_name in PJT_COLUMN_MAPPING.items():
            text = row.get(pjt_col)
            if pd.notna(text) and isinstance(text, str) and text.strip():
                sub_chunks = robust_text_splitter(text, MAX_CHARS_PER_CHUNK, CHUNK_OVERLAP)
                for sub_chunk in sub_chunks:
                    if sub_chunk.strip():
                        chunks_data.append({
                            'chunk_id': str(uuid.uuid4()), 'talent_id': talent_id,
                            'source_type': 'INDUSTRY_EXP', 'source_context': industry_name,
                            'text_chunk': sub_chunk.strip()
                        })

    return pd.DataFrame(interpreters_data), pd.DataFrame(chunks_data)

# ====================================================================
# --- 메인 실행 블록 (Main Execution Block) ---
# ====================================================================

def main():
    """전체 데이터 처리 파이프라인을 실행"""
    print("--- 최종 데이터 처리 파이프라인 시작 ---")
    start_time = time.time()

    # 1. 파일 로드
    print(f"[1/5] 원본 CSV 파일 로딩: {INPUT_CSV_PATH}")
    try:
        df = pd.read_csv(INPUT_CSV_PATH, encoding='utf-8')
    except UnicodeDecodeError:
        df = pd.read_csv(INPUT_CSV_PATH, encoding='euc-kr')
    print(f"-> 원본 데이터 {len(df)} 행 로드 완료.")

    # 2. ID 재부여
    print("\n[2/5] 모든 Talent_ID를 순차적으로 새로 부여합니다...")
    df = df.sort_index() # 원본 순서 보장
    for i, index in enumerate(df.index):
        df.loc[index, 'Talent_ID'] = f"TAL-{(i+1):03d}"
    print(f"-> {len(df)}명 모두에게 새 ID 부여 완료.")

    # 3. 데이터 구조화
    print("\n[3/5] 데이터 구조화 및 청킹 작업 수행...")
    interpreters_df, chunks_df = create_structured_data(df)
    print("-> 구조화 완료.")

    # 4. 파일 저장
    print("\n[4/5] 처리된 파일 저장 중...")
    interpreters_df.to_csv(OUTPUT_INTERPRETERS_PATH, index=False, encoding='utf-8-sig')
    print(f"-> '{OUTPUT_INTERPRETERS_PATH}' 저장 완료. ({len(interpreters_df)} 행)")
    chunks_df.to_csv(OUTPUT_CHUNKS_PATH, index=False, encoding='utf-8-sig')
    print(f"-> '{OUTPUT_CHUNKS_PATH}' 저장 완료. ({len(chunks_df)} 행)")

    # 5. 완료
    end_time = time.time()
    print("\n[5/5] 모든 작업 완료.")
    print(f"--- 총 소요 시간: {end_time - start_time:.2f}초 ---")

if __name__ == '__main__':
    main()
