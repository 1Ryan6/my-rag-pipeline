# Changelog

## [2026-07-29] - RAG Architecture Refactor & OCR Pipeline
- **Added:** New `/analyze` endpoint in `backend/api/routes.py` to bypass semantic vector search and retrieve full document context using ChromaDB metadata filtering (`where={"source": filename}`).
- **Verified:** Marker OCR pipeline functionality; successfully extracts and passes complex LaTeX math into the LLM context window.
- **Constraint Rule:** Architecture now enforces that `/query` is strictly for targeted top-k semantic search, while `/analyze` is strictly for full-document synthesis to prevent context dilution.
