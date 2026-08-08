import fitz
import nltk
import numpy as np
from nltk.tokenize import sent_tokenize

# Download required NLTK data for sentence tokenization on first run
try:
    nltk.data.find("tokenizers/punkt_tab")
except LookupError:
    nltk.download("punkt_tab")


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = ""
    for page in doc:
        text += page.get_text()
    return text


def chunk_text(text: str) -> list[str]:
    """
    Performs Buffered Semantic Chunking.
    1. Splits text into grammatical sentences.
    2. Groups into 3-sentence buffers.
    3. Calculates vector embeddings for each buffer using Ollama.
    4. Merges adjacent buffers until cosine similarity drops below 0.75.
    """
    sentences = sent_tokenize(text)
    if not sentences:
        return []

    # Group into buffers of 3 sentences
    buffer_size = 3
    buffers = []
    for i in range(0, len(sentences), buffer_size):
        buffer = " ".join(sentences[i : i + buffer_size]).strip()
        if buffer:
            buffers.append(buffer)

    if len(buffers) <= 1:
        return buffers

    from backend.services.vector_db import embed_texts

    # Batch embed the buffers using Ollama
    embeddings = embed_texts(buffers)

    def cosine_similarity(a, b):
        # Calculate mathematical similarity between two vectors
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    chunks = []
    current_chunk = buffers[0]

    # 0.75 is a strict threshold for detecting topic shifts in nomic-embed-text
    similarity_threshold = 0.75

    for i in range(1, len(buffers)):
        sim = cosine_similarity(embeddings[i - 1], embeddings[i])

        if sim < similarity_threshold:
            # Topic boundary detected, split here
            chunks.append(current_chunk)
            current_chunk = buffers[i]
        else:
            # Same topic, merge buffer into current chunk
            current_chunk += " " + buffers[i]

    chunks.append(current_chunk)
    return chunks
