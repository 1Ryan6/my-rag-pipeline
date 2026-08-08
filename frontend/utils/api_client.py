import json

import requests

BASE_URL = "http://localhost:8000"


def upload_pdfs(files):
    """Upload PDF files to the backend."""
    url = f"{BASE_URL}/upload"
    files_data = [
        ("files", (file.name, file.getvalue(), "application/pdf")) for file in files
    ]
    response = requests.post(url, files=files_data)
    response.raise_for_status()
    return response.json()


def query_rag_stream(question: str):
    """Query the backend and yield the response stream."""
    url = f"{BASE_URL}/query"
    payload = {"query": question}

    with requests.post(url, json=payload, stream=True) as response:
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "")

        # Handle SSE
        if "text/event-stream" in content_type:
            for line in response.iter_lines(decode_unicode=True):
                if line and line.startswith("data:"):
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        yield data.get(
                            "response",
                            data.get(
                                "content", data.get("chunk", data.get("text", ""))
                            ),
                        )
                    except json.JSONDecodeError:
                        yield data_str + " "
        else:
            # Parse the standard JSON response from the backend
            full_response = b"".join(response.iter_content(chunk_size=None)).decode(
                "utf-8"
            )
            try:
                data = json.loads(full_response)
                answer = data.get("answer", full_response)
                # Yield in chunks to simulate streaming for st.write_stream
                chunk_size = 20
                for i in range(0, len(answer), chunk_size):
                    yield answer[i : i + chunk_size]
            except json.JSONDecodeError:
                yield full_response
