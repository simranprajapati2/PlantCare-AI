import os
from pathlib import Path
from dotenv import load_dotenv
from backend.config import KNOWLEDGE_DIR

load_dotenv()
def retrieve_context(question: str, k: int=4):
    url=os.getenv("QDRANT_URL","").strip()
    key=os.getenv("QDRANT_API_KEY","").strip()
    if not url or not key:
        raise RuntimeError("Set QDRANT_URL and QDRANT_API_KEY in backend .env before using RAG.")
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_qdrant import QdrantVectorStore
    from qdrant_client import QdrantClient
    embeddings=HuggingFaceEmbeddings(model_name=os.getenv("HF_EMBEDDING_MODEL","sentence-transformers/all-MiniLM-L6-v2"))
    client=QdrantClient(url=url,api_key=key)
    store=QdrantVectorStore(client=client,collection_name=os.getenv("QDRANT_COLLECTION","plantcare_knowledge"),embedding=embeddings)
    docs=store.similarity_search(question,k=k)
    return [{"text":d.page_content,"source":d.metadata.get("source","knowledge_base")} for d in docs]

def ingest_knowledge():
    url=os.getenv("QDRANT_URL","").strip(); key=os.getenv("QDRANT_API_KEY","").strip()
    if not url or not key: raise RuntimeError("Configure QDRANT_URL and QDRANT_API_KEY first.")
    from langchain_community.document_loaders import DirectoryLoader, TextLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_qdrant import QdrantVectorStore
    from qdrant_client import QdrantClient
    files=list(KNOWLEDGE_DIR.glob("*.md"))+list(KNOWLEDGE_DIR.glob("*.txt"))
    if not files: raise RuntimeError("Add disease guides as .md or .txt files in knowledge_base/.")
    docs=[]
    for f in files:
        docs.extend(TextLoader(str(f),encoding="utf-8").load())
    chunks=RecursiveCharacterTextSplitter(chunk_size=800,chunk_overlap=120).split_documents(docs)
    embeddings=HuggingFaceEmbeddings(model_name=os.getenv("HF_EMBEDDING_MODEL","sentence-transformers/all-MiniLM-L6-v2"))
    client=QdrantClient(url=url,api_key=key)
    QdrantVectorStore.from_documents(chunks,embeddings,client=client,collection_name=os.getenv("QDRANT_COLLECTION","plantcare_knowledge"),force_recreate=True)
    return len(chunks)
