import os

import lancedb
import ollama
from core.config import settings
from lancedb.embeddings import get_registry
from lancedb.pydantic import LanceModel, Vector

os.makedirs(settings.LANCEDB_DIR, exist_ok=True)

db = lancedb.connect(settings.LANCEDB_DIR)
ollama_model = get_registry().get("ollama").create(name=settings.EMBEDDING_MODEL)


class Document(LanceModel):
    text: str = ollama_model.SourceField()
    vector: Vector(768) = (
        ollama_model.VectorField()
    )  # nomic-embed-text uses 768 dimensions
    source: str


# Create or open table
try:
    table = db.create_table("documents", schema=Document, exist_ok=True)
except Exception:
    table = db.open_table("documents")


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Maintained for the hybrid chunker to compute semantic boundaries"""
    embeddings = []
    for text in texts:
        response = ollama.embeddings(model=settings.EMBEDDING_MODEL, prompt=text)
        embeddings.append(response["embedding"])
    return embeddings


def add_documents(texts: list[str], metadatas: list[dict] | None = None):
    if not texts:
        return

    data = []
    for i, text in enumerate(texts):
        source = metadatas[i].get("source", "upload") if metadatas else "upload"
        # We don't need to pass 'vector' because LanceDB automatically calls Ollama!
        data.append({"text": text, "source": source})

    table.add(data)

    # Re-build the Full-Text Search (BM25) index after new data is added for Hybrid Search
    try:
        from lancedb.index import FTS

        table.create_index("text", config=FTS(), replace=True)
    except Exception:
        # Fallback for slightly older lancedb syntax just in case
        table.create_fts_index("text", replace=True)


def search_documents(query: str, n_results: int = 5) -> list[tuple[str, str]]:
    try:
        results = (
            table.search(query, query_type="hybrid")
            .limit(n_results)
            .to_pydantic(Document)
        )
        return [(doc.text, doc.source) for doc in results]
    except Exception:
        results = table.search(query).limit(n_results).to_pydantic(Document)
        return [(doc.text, doc.source) for doc in results]


def get_all_documents_by_source(filename: str) -> list[str]:
    # Query LanceDB with standard SQL where clause
    results = table.search().where(f"source = '{filename}'").to_pydantic(Document)
    return [doc.text for doc in results]


def list_documents() -> list[str]:
    """Returns a sorted list of unique source filenames in the database."""
    results = table.search().select(["source"]).to_arrow()
    sources = results["source"].to_pylist()
    return sorted(set(sources))


def delete_documents_by_source(filename: str) -> int:
    """Deletes all chunks belonging to the given source filename. Returns count deleted."""
    before = table.count_rows()
    table.delete(f"source = '{filename}'")
    after = table.count_rows()
    return before - after
