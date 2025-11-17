#!/usr/bin/env python3
"""Restructure evaluation feedback, merge profile data, and produce final resume CSV."""

import argparse
import pandas as pd


def restructure_feedback_data(df: pd.DataFrame) -> pd.DataFrame:
    print("원본 데이터 확인:")
    print(f"총 행 수: {len(df)}")
    print(f"고유 Talent_ID 수: {df['Talent_ID'].nunique()}")
    print(f"Feedback_Source 값들: {df['Feedback_Source'].unique()}")

    source_counts = df.groupby('Talent_ID')['Feedback_Source'].nunique()
    print(f"Feedback_Source가 2개가 아닌 Talent_ID들: {source_counts[source_counts != 2].index.tolist()}")

    base_info = df.groupby('Talent_ID')['Name'].first().reset_index()
    merged_data = df.groupby('Talent_ID').agg({
        'Evaluation_ID': lambda x: ' | '.join(str(val) for val in x.unique() if pd.notna(val)),
        'Project_Context': lambda x: ' | '.join(str(val) for val in x.unique() if pd.notna(val))
    }).reset_index()
    merged_data = merged_data.rename(columns={
        'Evaluation_ID': 'Evaluation_ID_merged',
        'Project_Context': 'Project_Context_merged'
    })

    client_data = df[df['Feedback_Source'] == '고객사'].groupby('Talent_ID').agg({
        'Feedback_Text': 'first',
        'Feedback_Rating': 'first',
        'Evaluation_Date': 'first'
    }).reset_index().rename(columns={
        'Feedback_Text': 'Client_Feedback_Text',
        'Feedback_Rating': 'Client_Feedback_Rating',
        'Evaluation_Date': 'Client_Evaluation_Date'
    })

    comlab_data = df[df['Feedback_Source'] == '커뮤니랩'].groupby('Talent_ID').agg({
        'Feedback_Text': 'first',
        'Feedback_Rating': 'first',
        'Evaluation_Date': 'first'
    }).reset_index().rename(columns={
        'Feedback_Text': 'Comlab_Feedback_Text',
        'Feedback_Rating': 'Comlab_Feedback_Rating',
        'Evaluation_Date': 'Comlab_Evaluation_Date'
    })

    result = base_info.copy()
    result = result.merge(merged_data, on='Talent_ID', how='left')
    result = result.merge(client_data, on='Talent_ID', how='left')
    result = result.merge(comlab_data, on='Talent_ID', how='left')

    final_columns = [
        'Talent_ID', 'Name', 'Evaluation_ID_merged', 'Project_Context_merged',
        'Client_Feedback_Text', 'Client_Feedback_Rating', 'Client_Evaluation_Date',
        'Comlab_Feedback_Text', 'Comlab_Feedback_Rating', 'Comlab_Evaluation_Date'
    ]
    result = result[final_columns]

    print("\n결과 검증:")
    print(f"결과 행 수: {len(result)}")
    print(f"고유 Talent_ID 수: {result['Talent_ID'].nunique()}")
    duplicated = result[result['Talent_ID'].duplicated()]['Talent_ID'].unique()
    if len(duplicated) > 0:
        print(f"[Warning] 중복된 Talent_ID들: {duplicated}")
        print(result[result['Talent_ID'].isin(duplicated)].sort_values('Talent_ID'))
    else:
        print("[OK] Talent_ID 중복 없음")

    return result


def clean_duplicate_talents(df_result: pd.DataFrame) -> pd.DataFrame:
    df_clean = df_result.drop_duplicates(subset=['Talent_ID'], keep='first').reset_index(drop=True)
    print(f"중복 제거 전: {len(df_result)}행")
    print(f"중복 제거 후: {len(df_clean)}행")
    return df_clean


def main() -> None:
    parser = argparse.ArgumentParser(description="Restructure evaluation data, merge with profiles, and optionally join resume CSVs")
    parser.add_argument("--feedback-csv", default="evaluation_Evaluation_Table_Details.csv", help="Feedback CSV path")
    parser.add_argument("--profile-csv", default="evaluation_Interpreter_Profile_Table_Data.csv", help="Profile CSV path")
    parser.add_argument("--output-csv", dest="profile_output_csv", default="profile_eval_merged_4add.csv", help="Merged profile/eval CSV output path")
    parser.add_argument("--feedback-skiprows", type=int, default=4)
    parser.add_argument("--profile-skiprows", type=int, default=2)
    parser.add_argument("--resume-csv", default="resume_13_csv.csv", help="Resume CSV to join with evaluation data")
    parser.add_argument("--existing-merged-csv", default="translator_6_resume_eval_merged.csv", help="Existing merged CSV to append (optional)")
    parser.add_argument("--final-output-csv", default="translator_19_resume_eval_merged.csv", help="Final combined output path")
    parser.add_argument("--resume-name-col", default="name")
    parser.add_argument("--eval-name-col", default="Name")
    parser.add_argument("--skip-final-merge", action="store_true", help="Only build profile/eval CSV and skip resume joins")
    args = parser.parse_args()

    df_feedback = pd.read_csv(args.feedback_csv, skiprows=args.feedback_skiprows)
    df_restructured = restructure_feedback_data(df_feedback)
    if df_restructured['Talent_ID'].nunique() != len(df_restructured):
        print("중복 정리 중...")
        df_restructured = clean_duplicate_talents(df_restructured)

    df_profile = pd.read_csv(args.profile_csv, skiprows=args.profile_skiprows)
    df_merged = df_profile.merge(df_restructured, how='left', on='Talent_ID')
    if 'Name_y' in df_merged.columns:
        df_merged = df_merged.drop(columns=['Name_y']).rename(columns={'Name_x': 'Name'})

    df_merged.to_csv(args.profile_output_csv, index=False)
    print(f"Saved merged CSV -> {args.profile_output_csv}")

    if args.skip_final_merge:
        return

    df_resume = pd.read_csv(args.resume_csv)
    print(f"Loaded resume CSV: {args.resume_csv} ({df_resume.shape[0]} rows)")
    df_resume_merged = df_resume.merge(
        df_merged,
        how='left',
        left_on=args.resume_name_col,
        right_on=args.eval_name_col
    )
    print(f"Resume merge shape: {df_resume_merged.shape}")

    frames = [df_resume_merged]
    if args.existing_merged_csv:
        df_existing = pd.read_csv(args.existing_merged_csv)
        print(f"Loaded existing merged CSV: {args.existing_merged_csv} ({df_existing.shape[0]} rows)")
        frames.insert(0, df_existing)

    df_final = pd.concat(frames, axis=0, ignore_index=True)
    print(f"Final combined shape: {df_final.shape}")
    df_final.to_csv(args.final_output_csv, index=False)
    print(f"Saved final CSV -> {args.final_output_csv}")


if __name__ == "__main__":
    main()
