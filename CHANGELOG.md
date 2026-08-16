# Changelog

## [2026-08-15] - Document Preview Architecture
- **Architectural Decision:** Added raw document storage alongside vector DB to enable pre-upload visual previews.
- **Design Rationale:** Users needed to view the original PDF before uploading, not just the extracted text. This required splitting the ingestion pipeline to persist the raw bytes in `backend/data/raw_docs/` for serving to the frontend via base64 iframes.

## [2026-08-12] - Chat Persistence & Document Library
- **Architectural Decision:** Migrated from stateless chat to an SQLite-backed session manager (`services/chat_store.py`).
- **Design Rationale:** Enabled robust multi-chat sessions and implemented a rolling 4-message sliding window for LLM context management to prevent context window overflow.
- **Architectural Decision:** Added Smart Query Routing via pre-flight intent classification (`classify_query_intent`).
- **Design Rationale:** Dynamically categorizes queries to route them to targeted hybrid search (RAG) or full-document synthesis (Map-Reduce) without manual user toggles.

## [2026-08-11] - LLM Telemetry & Clean Constant Refactoring
- **Architectural Decision:** Extracted magic numbers and implemented standard execution metadata (`debug_info`).
- **Design Rationale:** Improves observability of LLM generation (duration, prompt eval time, token counts) which is critical for performance tuning local models.

## [2026-08-08] - True Hybrid Search & NLP Semantic Chunking
- **Architectural Decision:** Replaced ChromaDB with LanceDB and built a custom NLP semantic chunker using `NLTK`.
- **Design Rationale:** ChromaDB was too heavy. LanceDB provides a lighter local footprint and allows for True Hybrid Search (Vector Cosine + Tantivy FTS). Character-based chunking was replaced with NLTK to enforce strict grammatical boundaries, improving RAG context quality.

## [2026-07-29] - RAG Architecture Refactor & Split Testing
- **Architectural Decision:** Established a two-tier Split Testing architecture and separated `/query` and `/analyze` endpoints.
- **Design Rationale:** Prevents CI runners from exhausting resources by mocking Ollama in Tier A tests, while ensuring Tier B tests run locally. The endpoint separation enforces strict bounds: `/query` for targeted search, `/analyze` for full-document synthesis.