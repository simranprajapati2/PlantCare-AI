"""
Ingest plant disease files (.md, .txt, .pdf) from knowledge_base/ into Qdrant.
Supports Qdrant Cloud (from .env) and local persistent Qdrant (./qdrant_db) fallback.
Run: python -m backend.rag.ingest
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv

from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, VectorParams

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

KB = ROOT / "knowledge_base"
LOCAL_QDRANT_DIR = ROOT / "qdrant_db"
MODEL = os.getenv("HF_EMBEDDING_MODEL", os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
COLLECTION = os.getenv("QDRANT_COLLECTION", "plantcare_knowledge")


_CACHED_CLIENT: QdrantClient | None = None
_CACHED_EMBEDDINGS: HuggingFaceEmbeddings | None = None


def get_embeddings() -> HuggingFaceEmbeddings:
    global _CACHED_EMBEDDINGS
    if _CACHED_EMBEDDINGS is None:
        _CACHED_EMBEDDINGS = HuggingFaceEmbeddings(
            model_name=MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _CACHED_EMBEDDINGS


def get_qdrant_client() -> QdrantClient:
    global _CACHED_CLIENT
    url = os.getenv("QDRANT_URL", "").strip()
    key = os.getenv("QDRANT_API_KEY", "").strip() or None
    if url:
        return QdrantClient(url=url, api_key=key)

    if _CACHED_CLIENT is not None:
        return _CACHED_CLIENT

    LOCAL_QDRANT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        _CACHED_CLIENT = QdrantClient(path=str(LOCAL_QDRANT_DIR))
    except Exception:
        # Fallback to in-memory Qdrant if local folder is locked across worker reloads
        _CACHED_CLIENT = QdrantClient(location=":memory:")
    return _CACHED_CLIENT


def load_and_chunk() -> list[Document]:
    if not KB.exists():
        raise SystemExit(f"knowledge_base folder missing at {KB}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100,
        separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""],
    )

    chunks: list[Document] = []
    for path in sorted(KB.rglob("*")):
        if not path.is_file() or path.name.lower() in {"readme.md", "disease_care_template.md"}:
            continue
        ext = path.suffix.lower()
        if ext in {".md", ".txt"}:
            raw_docs = TextLoader(str(path), encoding="utf-8").load()
        elif ext == ".pdf":
            raw_docs = PyPDFLoader(str(path)).load()
        else:
            continue

        for doc in raw_docs:
            sections = re.split(r"(?=^##\s+Class:\s*)", doc.page_content, flags=re.MULTILINE)
            for sec in sections:
                sec = sec.strip()
                if not sec:
                    continue
                m = re.search(r"^##\s+Class:\s*(.+)$", sec, flags=re.MULTILINE)
                class_label = m.group(1).strip() if m else "general"
                class_label_norm = re.sub(r"[^a-z0-9]+", "_", class_label.lower()).strip("_")
                plant = class_label.split("___")[0].replace("_", " ").title() if "___" in class_label else "General"
                sec_doc = Document(
                    page_content=sec,
                    metadata={
                        "source": path.name,
                        "class_label": class_label,
                        "class_label_norm": class_label_norm,
                        "plant": plant,
                    },
                )
                chunks.extend(splitter.split_documents([sec_doc]))
    return chunks


def ingest_knowledge() -> int:
    chunks = load_and_chunk()
    if not chunks:
        raise SystemExit("Add .md/.txt/.pdf disease reference documents under knowledge_base/")

    embeddings = get_embeddings()
    client = get_qdrant_client()
    dim = len(embeddings.embed_query("test plant leaf disease"))

    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)

    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )

    if os.getenv("QDRANT_URL", "").strip():
        try:
            client.create_payload_index(
                collection_name=COLLECTION,
                field_name="metadata.class_label_norm",
                field_schema=PayloadSchemaType.KEYWORD,
            )
        except Exception:
            pass

    vs = QdrantVectorStore(client=client, collection_name=COLLECTION, embedding=embeddings)
    vs.add_documents(chunks)
    print(f"Indexed {len(chunks)} knowledge chunks into {COLLECTION}")
    return len(chunks)


def main():
    ingest_knowledge()


if __name__ == "__main__":
    main()
