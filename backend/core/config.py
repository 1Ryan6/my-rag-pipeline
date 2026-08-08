import os


class Settings:
    PROJECT_NAME: str = "Transfer Oracle"
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CHROMA_DB_DIR: str = os.path.join(BASE_DIR, "data", "chromadb")
    EMBEDDING_MODEL: str = "nomic-embed-text"
    LLM_MODEL: str = "gemma4"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100


settings = Settings()
