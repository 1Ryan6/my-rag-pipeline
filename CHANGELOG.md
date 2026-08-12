# Changelog

## [2026-08-12] - Chat Persistence, Citations & Document Library
- **Document Management:** Implemented a full document library workflow. Added `GET /documents` and `DELETE /documents/{filename}` to the backend API. Built a frontend Library sidebar to list and remove indexed PDFs from LanceDB.
- **Persistent Chat Sessions:** Migrated from stateless chat to a robust, SQLite-backed session manager (`services/chat_store.py`). Features full CRUD routing for multi-chat sessions and implements a rolling 4-message sliding window for LLM context management.
- **Source Citations & UI Improvements:** Refactored the retrieval pipeline to return `(text, source)` tuples. Injected `[Source: filename]` tags into system prompts to enforce strict LLM citations. The Streamlit frontend now renders beautifully formatted, collapsible "📄 Sources" accordions with emerald green citation pills.
- **Smart Query Routing:** Built pre-flight intent classification (`classify_query_intent`) into `/query`. The system now dynamically categorizes user queries and automatically routes them to either targeted hybrid search (RAG) or full-document synthesis analysis without requiring the user to switch endpoints.

## [2026-08-11] - LLM Telemetry & Clean Constant Refactoring
- **Code Structure Optimization:** Extracted magic numbers in `backend/services/llm.py` to top-level constants (`DEFAULT_TEMPERATURE`, `DEFAULT_MAX_PREDICT_TOKENS`, `UNLIMITED_PREDICT_TOKENS`, `ANALYZE_CONTEXT_WINDOW`, `NANOSECONDS_TO_MS`).
- **Telemetry Enhancements:** Updated `generate_response()` to compute and return detailed execution metadata (`debug_info` dict containing total duration, prompt eval time, and token counts).
- **Bug Fix:** Fixed telemetry crash in `/analyze` endpoint by ensuring `analyze_document` computes and returns the same `debug_info` struct as `generate_response`.

## [2026-08-08] - True Hybrid Search & NLP Semantic Chunking
- **Database Migration:** Completely replaced ChromaDB with LanceDB (`backend/services/vector_db.py`).
- **Feature (Retrieval):** Implemented True Hybrid Search via LanceDB using parallel Vector Cosine search + Tantivy FTS (BM25 Keyword) search during `/query`.
- **Feature (Ingestion):** Ripped out naïve character-based chunking. Built a custom Hybrid Semantic Chunker in `backend/services/document.py` using `NLTK` to enforce strict grammatical sentence boundaries and group text via Ollama buffer embedding similarities.
- **Dependencies Removed:** Eliminated `chromadb`, `langchain`, and `langchain-text-splitters` for a dramatically lighter local footprint. Added `lancedb`, `tantivy`, `pyarrow`, `numpy`, and `nltk`.
- **Test Suite Update:** Refactored Tier A unit tests in `tests/unit/` to mock LanceDB tables instead of the deprecated `chromadb.EphemeralClient()`.

## [2026-08-07] - CI/CD Pipeline & Split Testing Architecture
- **Added:** `ci.yml` GitHub Actions pipeline running `uv sync` and strict `ruff` linting on push.
- **Architectural Shift:** Established a two-tier Split Testing architecture using `pytest`.
- **Added:** Tier A (Unit) in `tests/unit/` using `unittest.mock` to heavily mock Ollama daemon for lightning-fast, CI-safe execution.
- **Added:** Tier B (Integration/E2E) in `tests/integration/` utilizing real Ollama API calls and PyMuPDF mock ingestion to verify LLM system constraints (hallucination refusal, scratchpad obedience).
- **Constraint Rule:** Tier B integration tests are explicitly blocked from GitHub Actions via `-m "not integration"` to prevent compute/memory exhaustion on free CI runners. Must be run locally on Metal architecture.

## [2026-07-29] - RAG Architecture Refactor & OCR Pipeline
- **Added:** New `/analyze` endpoint in `backend/api/routes.py` to bypass semantic vector search and retrieve full document context using metadata filtering (`where={"source": filename}`).
- **Verified:** Marker OCR pipeline functionality; successfully extracts and passes complex LaTeX math into the LLM context window.
- **Constraint Rule:** Architecture now enforces that `/query` is strictly for targeted top-k semantic search, while `/analyze` is strictly for full-document synthesis to prevent context dilution.