import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
import sys
import os

# Add the backend directory to python path so we can import modules natively
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend"))
)

from main import app
import chromadb
from services import vector_db


@pytest.fixture
def client():
    """Returns a FastAPI TestClient."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def mock_chroma_ephemeral(monkeypatch):
    """
    Automatically mock ChromaDB for all tests to use an ephemeral (RAM-only) client,
    preventing unit tests from writing to the real 'data/chromadb' directory.
    """
    ephemeral_client = chromadb.EphemeralClient()
    monkeypatch.setattr(vector_db, "client", ephemeral_client)

    # Re-create the collection in the ephemeral client
    collection = ephemeral_client.get_or_create_collection(name="documents")
    monkeypatch.setattr(vector_db, "collection", collection)

    yield ephemeral_client


@pytest.fixture
def mock_ollama():
    """
    Provides mock patches for ollama API calls to ensure unit tests are fast
    and do not rely on the local Ollama daemon running.
    """
    with (
        patch("services.llm.ollama.chat") as mock_chat,
        patch("services.vector_db.ollama.embeddings") as mock_embeddings,
    ):
        # Configure default mock returns
        mock_chat.return_value = {
            "message": {"content": "This is a mocked LLM response."}
        }
        mock_embeddings.return_value = {"embedding": [0.1, 0.2, 0.3]}

        yield mock_chat, mock_embeddings
