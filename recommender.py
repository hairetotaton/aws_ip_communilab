
import pickle
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

def load_embeddings(embedding_path):
    """
    Loads the saved interpreter embeddings.
    """
    try:
        with open(embedding_path, 'rb') as f:
            embedding_dict = pickle.load(f)
        return embedding_dict
    except FileNotFoundError:
        print(f"Error: Embedding file not found at {embedding_path}")
        return None

def recommend_interpreters(project_description, embedding_dict, model, top_k=2):
    """
    Recommends the top_k most suitable interpreters based on the project description.
    """
    if not embedding_dict:
        print("Embedding data is not loaded.")
        return []

    # Generate embedding for the project description
    query_embedding = model.encode([project_description])

    # Separate talent IDs and their embeddings
    talent_ids = list(embedding_dict.keys())
    interpreter_embeddings = np.array(list(embedding_dict.values()))

    # Calculate cosine similarity
    similarities = cosine_similarity(query_embedding, interpreter_embeddings)[0]

    # Get the indices of the top_k most similar interpreters
    top_k_indices = similarities.argsort()[-top_k:][::-1]

    # Get the corresponding talent IDs and their scores
    recommendations = []
    for idx in top_k_indices:
        recommendations.append({
            'Talent_ID': talent_ids[idx],
            'similarity_score': similarities[idx]
        })
    
    return recommendations

if __name__ == '__main__':
    EMBEDDING_PKL_PATH = '/home/ec2-user/environment/AWS_IP_Communilab/Draft_2nd/interpreter_embeddings.pkl'
    MODEL_NAME = 'jhgan/ko-sroberta-multitask'

    # Load resources
    print("Loading embeddings and model...")
    embeddings_dict = load_embeddings(EMBEDDING_PKL_PATH)
    embedding_model = SentenceTransformer(MODEL_NAME)

    if embeddings_dict:
        # Example project description
        sample_project_description = "반도체 기술 관련 국제 컨퍼런스에서 활동할 전문 통역사가 필요합니다. 최신 반도체 공정 및 기술 용어에 대한 깊은 이해가 필수적입니다."

        print(f"\n--- Recommendation Request ---")
        print(f"Project Description: {sample_project_description}")
        
        # Get recommendations
        recommended_interpreters = recommend_interpreters(
            project_description=sample_project_description, 
            embedding_dict=embeddings_dict, 
            model=embedding_model,
            top_k=2
        )

        print("\n--- Top 2 Recommendations ---")
        if recommended_interpreters:
            for i, rec in enumerate(recommended_interpreters):
                print(f"{i+1}. Talent ID: {rec['Talent_ID']}, Score: {rec['similarity_score']:.4f}")
        else:
            print("No recommendations could be generated.")
