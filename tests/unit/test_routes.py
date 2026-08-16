def test_upload_no_files(client):
    """Test that the /upload route fails gracefully when no files are provided."""
    response = client.post("/upload")
    assert response.status_code == 422


def test_upload_not_pdf(client, mock_ollama):
    """Test that uploading a non-PDF file results in a 400 failure."""
    files = {"files": ("test.txt", b"Hello world", "text/plain")}
    response = client.post("/upload", files=files)

    assert response.status_code == 400
    data = response.json()
    assert len(data["failures"]) == 1
    assert data["failures"][0]["filename"] == "test.txt"
    assert "Not a PDF" in data["failures"][0]["error"]


def test_upload_success_mocked(client, mock_ollama):
    """Test a successful PDF upload using mocked embeddings."""
    from unittest.mock import patch

    with patch("api.routes.extract_text_from_pdf_bytes") as mock_extract:
        mock_extract.return_value = "This is a fake PDF text."
        files = {"files": ("test.pdf", b"%PDF-dummy", "application/pdf")}
        response = client.post("/upload", files=files)

        assert response.status_code == 200
        data = response.json()
        assert len(data["successes"]) == 1
        assert data["total_chunks_added"] > 0


def test_query_mocked(client, mock_ollama):
    """Test the /query endpoint with mocked LLM and DB."""
    from services.vector_db import add_documents

    add_documents(["Dummy context chunk"])

    response = client.post("/query", json={"query": "What is this?"})
    assert response.status_code == 200
    data = response.json()

    assert data["answer"] == "This is a mocked LLM response."
    assert len(data["context"]) >= 1
    assert "Dummy context chunk" in data["context"]


def test_get_document_content_mocked(client):
    """Test retrieving document content chunks for UI previewing."""
    from unittest.mock import patch

    with patch("api.routes.get_all_documents_by_source") as mock_get_all:
        mock_get_all.return_value = ["Chunk 1 text", "Chunk 2 text"]
        response = client.get("/documents/test_doc.pdf/content")
        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == "test_doc.pdf"
        assert data["total_chunks"] == 2
        assert data["chunks"] == ["Chunk 1 text", "Chunk 2 text"]
