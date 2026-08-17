import os

import requests

API_BASE = os.getenv("API_BASE", "http://localhost:8000")
BASE_URL = API_BASE


def upload_pdfs(files):
    """Upload PDF files to the backend."""
    url = f"{BASE_URL}/upload"
    files_data = [
        ("files", (file.name, file.getvalue(), "application/pdf")) for file in files
    ]
    response = requests.post(url, files=files_data)
    data = response.json()
    # Surface real failure reasons instead of a raw HTTP error
    if response.status_code == 400:
        failures = data.get("failures", [])
        reasons = "; ".join(f"{f['filename']}: {f['error']}" for f in failures)
        raise ValueError(reasons or "Upload failed.")
    response.raise_for_status()
    return data


def list_documents() -> list[str]:
    """Retrieves list of all indexed document filenames."""
    url = f"{BASE_URL}/documents"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def get_document_text(filename: str) -> dict:
    """Retrieves full human-readable extracted text of a document for previewing."""
    url = f"{BASE_URL}/documents/{filename}/text"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()


def get_raw_document_bytes(filename: str) -> bytes:
    """Fetches original PDF bytes for downloading/inline viewing."""
    url = f"{BASE_URL}/documents/{filename}/raw"
    response = requests.get(url)
    response.raise_for_status()
    return response.content


def delete_document(filename: str) -> dict:
    """Deletes a document from the vector database by filename."""
    response = requests.delete(f"{API_BASE}/documents/{filename}", timeout=10)
    response.raise_for_status()
    return response.json()


def query_rag(query: str, history: list[dict] | None = None) -> dict:
    """
    Sends a query to the RAG backend and returns the full response dict:
    {"answer": str, "sources": list[str], "context": list[str]}
    """
    url = f"{BASE_URL}/query"
    payload = {"query": query, "history": history or []}
    response = requests.post(url, json=payload, timeout=120)
    response.raise_for_status()
    return response.json()


def query_rag_stream(query: str, history: list[dict] | None = None):
    """
    Compatibility wrapper that yields the answer text in chunks for st.write_stream.
    Call query_rag() directly when you need the sources list.
    """
    data = query_rag(query, history)
    answer = data.get("answer", "")
    chunk_size = 20
    for i in range(0, len(answer), chunk_size):
        yield answer[i : i + chunk_size]


def list_chats() -> list[dict]:
    response = requests.get(f"{API_BASE}/chats", timeout=10)
    response.raise_for_status()
    return response.json()


def create_chat(title: str = "New Chat") -> dict:
    response = requests.post(f"{API_BASE}/chats", json={"title": title}, timeout=10)
    response.raise_for_status()
    return response.json()


def delete_chat(chat_id: str) -> None:
    response = requests.delete(f"{API_BASE}/chats/{chat_id}", timeout=10)
    response.raise_for_status()


def rename_chat(chat_id: str, title: str) -> None:
    response = requests.patch(
        f"{API_BASE}/chats/{chat_id}/rename", json={"title": title}, timeout=10
    )
    response.raise_for_status()


def get_chat_messages(chat_id: str) -> list[dict]:
    response = requests.get(f"{API_BASE}/chats/{chat_id}/messages", timeout=10)
    response.raise_for_status()
    return response.json()


def post_message(chat_id: str, role: str, content: str) -> dict:
    response = requests.post(
        f"{API_BASE}/chats/{chat_id}/messages",
        json={"role": role, "content": content},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def analyze_document(
    filename: str,
    prompt: str = "Summarize all main topics, concepts, and problem types covered in this document.",
) -> dict:
    """Triggers the Map-Reduce sequential agent analysis for a document."""
    url = f"{BASE_URL}/analyze"
    payload = {"filename": filename, "prompt": prompt}
    response = requests.post(url, json=payload, timeout=300)
    response.raise_for_status()
    return response.json()
