import os
import shutil
import sys
import tempfile
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

# Add the backend directory to python path so we can import modules natively
sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend"))
)

# Mock LanceDB directory BEFORE importing app
temp_dir = tempfile.mkdtemp()
from core.config import settings

settings.LANCEDB_DIR = temp_dir

from main import app


@pytest.fixture(scope="session", autouse=True)
def cleanup_lancedb():
    yield
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def client():
    """Returns a FastAPI TestClient."""
    return TestClient(app)


@pytest.fixture
def mock_ollama():
    """
    Provides mock patches for ollama API calls to ensure unit tests are fast
    and do not rely on the local Ollama daemon running.
    """
    with (
        patch("services.llm.ollama.chat") as mock_chat,
        patch("services.vector_db.ollama.embeddings") as mock_embeddings,
        patch("ollama.Client.embed") as mock_client_embed,
    ):
        # Configure default mock returns
        mock_chat.return_value = {
            "message": {"content": "This is a mocked LLM response."}
        }
        mock_embeddings.return_value = {"embedding": [0.1] * 768}

        # LanceDB calls ollama.Client.embed under the hood
        mock_client_embed.side_effect = lambda **kwargs: type(
            "FakeResponse",
            (),
            {"embeddings": [[0.1] * 768] * len(kwargs.get("input", [""]))},
        )()

        yield mock_chat, mock_embeddings
