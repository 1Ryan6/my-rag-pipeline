import os


class Settings:
    PROJECT_NAME: str = "Personal RAG Assistant"
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    LANCEDB_DIR: str = os.path.join(BASE_DIR, "data", "lancedb")
    RAW_DOCS_DIR: str = os.path.join(BASE_DIR, "data", "raw_docs")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemma2:27b")
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100


settings = Settings()
