# Changelog

## [2026-08-07] - CI/CD Pipeline & Split Testing Architecture
- **Added:** `ci.yml` GitHub Actions pipeline running `uv sync` and strict `ruff` linting on push.
- **Architectural Shift:** Established a two-tier Split Testing architecture using `pytest`.
- **Added:** Tier A (Unit) in `tests/unit/` using `unittest.mock` to heavily mock Ollama daemon and enforce `chromadb.EphemeralClient()` for lightning-fast, CI-safe execution.
- **Added:** Tier B (Integration/E2E) in `tests/integration/` utilizing real Ollama API calls and PyMuPDF mock ingestion to verify LLM system constraints (hallucination refusal, scratchpad obedience).
- **Constraint Rule:** Tier B integration tests are explicitly blocked from GitHub Actions via `-m "not integration"` to prevent compute/memory exhaustion on free CI runners. Must be run locally on Metal architecture.

## [2026-08-08] - True Hybrid Search & NLP Semantic Chunking
- **Database Migration:** Completely replaced ChromaDB with LanceDB (`backend/services/vector_db.py`).
- **Feature (Retrieval):** Implemented True Hybrid Search via LanceDB using parallel Vector Cosine search + Tantivy FTS (BM25 Keyword) search during `/query`.
- **Feature (Ingestion):** Ripped out naïve character-based chunking. Built a custom Hybrid Semantic Chunker in `backend/services/document.py` using `NLTK` to enforce strict grammatical sentence boundaries and group text via Ollama buffer embedding similarities.
- **Dependencies Removed:** Eliminated `chromadb`, `langchain`, and `langchain-text-splitters` for a dramatically lighter local footprint. Added `lancedb`, `tantivy`, `pyarrow`, `numpy`, and `nltk`.

## [2026-07-29] - RAG Architecture Refactor & OCR Pipeline
- **Added:** New `/analyze` endpoint in `backend/api/routes.py` to bypass semantic vector search and retrieve full document context using ChromaDB metadata filtering (`where={"source": filename}`).
- **Verified:** Marker OCR pipeline functionality; successfully extracts and passes complex LaTeX math into the LLM context window.
- **Constraint Rule:** Architecture now enforces that `/query` is strictly for targeted top-k semantic search, while `/analyze` is strictly for full-document synthesis to prevent context dilution.
