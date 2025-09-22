import pandas as pd
import requests
from langchain.vectorstores import FAISS
from langchain.docstore.document import Document
from langchain.embeddings.base import Embeddings
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain.text_splitter import RecursiveCharacterTextSplitter

# --- 설정값 ---
OLLAMA_HOST = "http://54.80.195.41:11434"
OLLAMA_MODEL = "bge-m3"
CSV_PATH = "interpreter_chunks.csv"
VECTORSTORE_PATH = "faiss_ollama_index"

class OllamaEmbeddings(Embeddings):
    def __init__(self, model=OLLAMA_MODEL, host=OLLAMA_HOST):
        self.model = model
        self.url = f"{host}/api/embeddings"

    def _embed(self, text):
        res = requests.post(self.url, json={"model": self.model, "prompt": text})
        res.raise_for_status()
        return res.json()["embedding"]

    def embed_documents(self, texts):
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        return self._embed(text)


# --- 2. CSV → 청크 문서 로드 함수 (BM25용) ---
def load_chunks_from_csv(csv_path):
    df = pd.read_csv(csv_path).fillna("")
    documents = []

    for index, row in df.iterrows():
        content = str(row["text_chunk"]).strip()
        if not content:
            continue
            
        metadata = {
            "chunk_id": row["chunk_id"],
            "talent_id": row["talent_id"],
            "source_type": row["source_type"],
            "source_context": row["source_context"],
            "row": index
        }

        documents.append(Document(page_content=content, metadata=metadata))

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    return splitter.split_documents(documents)

documents = load_chunks_from_csv(CSV_PATH)  # 문서 로드
embeddings = OllamaEmbeddings()  # 임베딩 모델
vectorstore = FAISS.from_documents(documents, embeddings)  # 벡터 DB 생성
vectorstore.save_local(VECTORSTORE_PATH)  # 로컬에 저장