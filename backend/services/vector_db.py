import os
import uuid

import chromadb
import ollama
from core.config import settings

os.makedirs(settings.CHROMA_DB_DIR, exist_ok=True)
client = chromadb.PersistentClient(path=settings.CHROMA_DB_DIR)
collection = client.get_or_create_collection(name="documents")


def embed_texts(texts: list[str]) -> list[list[float]]:
    embeddings = []
    # Ollama embedding endpoint can process strings or lists, but sending one by one or small batches is safer
    for text in texts:
        response = ollama.embeddings(model=settings.EMBEDDING_MODEL, prompt=text)
        embeddings.append(response["embedding"])
    return embeddings


def add_documents(texts: list[str], metadatas: list[dict] | None = None):
    if not texts:
        return
    embeddings = embed_texts(texts)
    ids = [str(uuid.uuid4()) for _ in texts]
    if metadatas is None:
        metadatas = [{"source": "upload"} for _ in texts]
    collection.add(embeddings=embeddings, documents=texts, metadatas=metadatas, ids=ids)


def search_documents(query: str, n_results: int = 3) -> list[str]:
    query_embedding = embed_texts([query])[0]
    results = collection.query(query_embeddings=[query_embedding], n_results=n_results)
    if not results["documents"] or not results["documents"][0]:
        return []
    return results["documents"][0]


def get_all_documents_by_source(filename: str) -> list[str]:
    results = collection.get(where={"source": filename})
    if not results or not results.get("documents"):
        return []
    return results["documents"]
