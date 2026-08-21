import os
from typing import ClassVar


class Settings:
    PROJECT_NAME: str = "Personal RAG Assistant"
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    LANCEDB_DIR: str = os.path.join(BASE_DIR, "data", "lancedb")
    RAW_DOCS_DIR: str = os.path.join(BASE_DIR, "data", "raw_docs")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemma2:27b")
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    # Directories the FileSystem MCP server is permitted to read.
    # Add more paths here to expand the sandbox.
    MCP_ALLOWED_DIRS: ClassVar[list[str]] = [
        os.path.join(BASE_DIR, "data", "raw_docs"),
    ]


settings = Settings()
