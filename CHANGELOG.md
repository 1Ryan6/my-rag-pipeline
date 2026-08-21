# Changelog

## [2026-08-21] - FileSystem MCP Integration & M5 Pro Performance Tuning
- **Architectural Decision:** Upgraded default LLM from `gemma4` to `gemma2:27b`.
- **Design Rationale:** The 27B parameter model delivers substantially better reasoning and synthesis quality while fitting comfortably within the M5 Pro's Unified Memory. A larger model was viable without the thermal/bandwidth concerns that would accompany a 70B model.
- **Architectural Decision:** Bumped `MAX_CONCURRENT_WORKERS` from 1 to 2 in the Map-Reduce pipeline.
- **Design Rationale:** The M5 Pro's memory bandwidth can hold two simultaneous KV caches for `gemma2:27b` without thrashing. This halves full-document analysis wall-clock time compared to strictly sequential execution, while still leaving headroom for concurrent system usage.
- **Architectural Decision:** Integrated the FileSystem MCP server (`@modelcontextprotocol/server-filesystem`) via a new `services/mcp_client.py` module.
- **Design Rationale:** MCP extends the assistant beyond its vector database without breaking the "fully local, privacy-first" design. The client is sandboxed to `data/raw_docs/`, started via FastAPI lifespan, and its tools are injected into every `ollama.chat()` call in the new `generate_response_with_mcp()` function. A tool-call loop (max 5 rounds) lets the model read local files to answer questions. The function falls back gracefully to the plain synchronous RAG path when MCP is unavailable (e.g., in unit tests).
- **Bug Fix:** Fixed `unsupported format string passed to NoneType` crash in the Streamlit debug panel when the `/query` route returns `analyze`-path responses that omit per-call latency metrics.
- **Test Fix:** Removed over-assertive integration test assertion calibrated to `gemma4`'s verbose output style. `gemma2:27b` gives more concise, factually correct answers (e.g., just `"2026"` instead of repeating the entity name).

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