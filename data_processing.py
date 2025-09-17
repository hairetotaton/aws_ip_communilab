
import pandas as pd
import re

def clean_text(text):
    """
    Removes special characters, and extra whitespaces from the text.
    """
    if not isinstance(text, str):
        return ''
    text = re.sub(r'\s+', ' ', text)  # Replace multiple whitespaces with a single space
    text = re.sub(r'[^\w\s,.]', '', text)  # Remove special characters except for comma and period
    return text.strip()

def create_unified_profile(row):
    """
    Creates a unified text profile for an interpreter from a row of the DataFrame.
    """
    profile_parts = []

    # 1. Specialization
    if 'Specialization_Tags' in row and pd.notna(row['Specialization_Tags']):
        profile_parts.append(f"전문 분야: {row['Specialization_Tags']}.")

    # 2. Certifications
    if 'certifications' in row and pd.notna(row['certifications']):
        profile_parts.append(f"자격증: {row['certifications']}.")

    # 3. Work Experience
    if 'work_experience' in row and pd.notna(row['work_experience']):
        cleaned_experience = clean_text(row['work_experience'])
        profile_parts.append(f"주요 경력: {cleaned_experience}")

    # 4. Other Details (Detailed Experience)
    if 'other_details' in row and pd.notna(row['other_details']):
        cleaned_details = clean_text(row['other_details'])
        profile_parts.append(f"상세 경력: {cleaned_details}")

    # 5. Feedback
    client_feedback = clean_text(row.get('Client_Feedback_Text', ''))
    comlab_feedback = clean_text(row.get('Comlab_Feedback_Text', ''))
    
    if client_feedback:
        profile_parts.append(f"고객 피드백: {client_feedback}")
    if comlab_feedback:
        profile_parts.append(f"내부 피드백: {comlab_feedback}")

    return ' '.join(profile_parts)

def process_interpreter_data(input_path, output_path):
    """
    Loads interpreter data, creates unified profiles, and saves the result.
    """
    try:
        df = pd.read_csv(input_path)
        
        # Apply the function to create the 'unified_profile' column
        df['unified_profile'] = df.apply(create_unified_profile, axis=1)
        
        # Select relevant columns for the output
        output_df = df[['name', 'Talent_ID', 'unified_profile']]
        
        # Save the processed data
        output_df.to_csv(output_path, index=False, encoding='utf-8-sig')
        
        print(f"Processed data saved to {output_path}")
        print("\nFirst 3 profiles:")
        for i, profile in enumerate(output_df['unified_profile'].head(3)):
            print(f"--- Profile {i+1} ---")
            print(profile)
            print()

    except FileNotFoundError:
        print(f"Error: The file was not found at {input_path}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == '__main__':
    INPUT_CSV_PATH = '/home/ec2-user/environment/AWS_IP_Communilab/Draft_2nd/Dev/interpreter_resume_evaluation/translator_6_resume_eval_merged.csv'
    OUTPUT_CSV_PATH = '/home/ec2-user/environment/AWS_IP_Communilab/Draft_2nd/processed_interpreters.csv'
    process_interpreter_data(INPUT_CSV_PATH, OUTPUT_CSV_PATH)
