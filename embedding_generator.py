
import pandas as pd
import pickle
from sentence_transformers import SentenceTransformer

def generate_embeddings(input_path, output_path):
    """
    Loads processed interpreter profiles, generates embeddings, and saves them to a file.
    """
    try:
        # Load the processed data
        df = pd.read_csv(input_path)

        # Load a pre-trained Korean sentence transformer model
        print("Loading sentence transformer model...")
        model = SentenceTransformer('jhgan/ko-sroberta-multitask')

        # Ensure the profile column exists
        if 'unified_profile' not in df.columns:
            print("Error: 'unified_profile' column not found in the input file.")
            return

        # Convert profiles to a list, handling potential NaN values
        profiles = df['unified_profile'].fillna('').tolist()
        talent_ids = df['Talent_ID'].tolist()

        # Generate embeddings
        print("Generating embeddings for all profiles... This may take a while.")
        embeddings = model.encode(profiles, show_progress_bar=True)

        # Create a dictionary mapping Talent_ID to its embedding
        embedding_dict = {tid: emb for tid, emb in zip(talent_ids, embeddings)}

        # Save the dictionary to a pickle file
        with open(output_path, 'wb') as f:
            pickle.dump(embedding_dict, f)
        
        print(f"\nEmbeddings successfully generated and saved to {output_path}")
        print(f"Total of {len(embedding_dict)} interpreters were processed.")

    except FileNotFoundError:
        print(f"Error: The file was not found at {input_path}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == '__main__':
    INPUT_CSV_PATH = '/home/ec2-user/environment/AWS_IP_Communilab/Draft_2nd/processed_interpreters.csv'
    OUTPUT_PKL_PATH = '/home/ec2-user/environment/AWS_IP_Communilab/Draft_2nd/interpreter_embeddings.pkl'
    generate_embeddings(INPUT_CSV_PATH, OUTPUT_PKL_PATH)
