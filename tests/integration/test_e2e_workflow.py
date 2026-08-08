import os
import sys
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

# Add the root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))
from backend.main import app


@pytest.mark.integration
def test_e2e_rag_workflow():
    """
    Simulates a full user workflow: Upload -> Query -> Analyze.
    This test uses a mocked PDF parser to avoid needing real PDF files,
    but it uses the REAL Ollama daemon for embeddings and generation.
    """
    client = TestClient(app)

    # 1. Upload a Document
    # We patch the PDF extractor so we can pass in a dummy text string instead of a real PDF binary
    with patch("api.routes.extract_text_from_pdf_bytes") as mock_extract:
        mock_extract.return_value = (
            "SECRET DOCUMENT: The password to the mainframe is 'OllamaRocks2026'. "
            "The system is guarded by a dragon."
        )
        files = {"files": ("secret.pdf", b"%PDF-dummy", "application/pdf")}
        upload_resp = client.post("/upload", files=files)

        assert upload_resp.status_code == 200, f"Upload failed: {upload_resp.json()}"
        upload_data = upload_resp.json()
        assert len(upload_data["successes"]) == 1
        assert upload_data["total_chunks_added"] > 0

    # 2. Query the Document
    # This actually hits the real Ollama daemon for embeddings (search) and generation
    query_resp = client.post(
        "/query", json={"query": "What is the password to the mainframe?"}
    )
    assert query_resp.status_code == 200
    query_data = query_resp.json()

    assert "OllamaRocks2026" in query_data["answer"]
    assert len(query_data["context"]) >= 1

    # 3. Analyze the Document
    # This bypasses semantic search and passes all chunks to the LLM
    analyze_resp = client.post(
        "/analyze",
        json={
            "filename": "secret.pdf",
            "prompt": "List the security mechanisms mentioned.",
        },
    )
    assert analyze_resp.status_code == 200
    analyze_data = analyze_resp.json()

    assert "dragon" in analyze_data["analysis"].lower()
