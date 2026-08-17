import asyncio

import ollama
from core.config import settings
from services.llm import clean_llm_response
from services.vector_db import get_all_documents_by_source

# Maximum number of sub-agent workers allowed to run concurrently.
# Prevents GPU/CPU memory saturation when analyzing large documents.
MAX_CONCURRENT_WORKERS = 1

_semaphore = asyncio.Semaphore(MAX_CONCURRENT_WORKERS)
_async_client = ollama.AsyncClient()


async def _analyze_chunk_batch(
    batch_index: int, total_batches: int, prompt: str, text_batch: str
) -> str:
    """
    Worker task ('Map' phase): Analyzes a batch of document chunks independently.

    Acquires the global semaphore before calling the LLM to ensure no more than
    MAX_CONCURRENT_WORKERS inference requests are active at the same time.
    """
    messages = [
        {
            "role": "system",
            "content": (
                "You are an analytical sub-agent processing a segment of a larger document. "
                "Extract all key facts, topics, and findings relevant to the user's task. "
                "Be direct, concise, and factual. Base your output ONLY on the segment provided."
            ),
        },
        {
            "role": "user",
            "content": f"Segment ({batch_index + 1}/{total_batches}):\n{text_batch}\n\nTask: {prompt}",
        },
    ]

    async with _semaphore:
        response = await _async_client.chat(
            model=settings.LLM_MODEL,
            messages=messages,
            options={"temperature": 0.0, "num_predict": 2048, "num_ctx": 8192},
        )

    msg = response["message"]
    content = msg.get("content", "")
    thinking = msg.get("thinking", "") or ""

    # If content is empty because reasoning consumed tokens, fallback to thinking block
    raw = content if content and content.strip() else thinking
    return clean_llm_response(raw)


async def run_sequential_analysis(
    filename: str, prompt: str, batch_size: int = 4
) -> dict:
    """
    Sequential Map-Reduce Orchestrator:
    1. Fetches all text chunks for the given filename from LanceDB.
    2. Groups chunks into batches of `batch_size`.
    3. Processes batch tasks sequentially using asyncio.gather (Map phase),
       throttled to MAX_CONCURRENT_WORKERS concurrent LLM call (1 at a time).
    4. Synthesizes all intermediate summaries into a final report (Reduce phase).
    """
    chunks = get_all_documents_by_source(filename)
    if not chunks:
        raise ValueError(f"No document found in database with filename '{filename}'")

    batches = [
        "\n\n".join(chunks[i : i + batch_size])
        for i in range(0, len(chunks), batch_size)
    ]
    total_batches = len(batches)

    # ── MAP PHASE ────────────────────────────────────────────────────────────
    # Process worker tasks sequentially. The semaphore throttles actual
    # concurrent LLM calls to MAX_CONCURRENT_WORKERS (1).
    map_tasks = [
        _analyze_chunk_batch(idx, total_batches, prompt, batch_text)
        for idx, batch_text in enumerate(batches)
    ]
    intermediate_summaries = await asyncio.gather(*map_tasks)

    # ── REDUCE PHASE ─────────────────────────────────────────────────────────
    if len(intermediate_summaries) == 1:
        final_analysis = intermediate_summaries[0]
    else:
        combined_summaries = "\n\n--- Segment Analysis ---\n\n".join(
            f"Segment {i + 1}:\n{summary}"
            for i, summary in enumerate(intermediate_summaries)
        )
        reduce_messages = [
            {
                "role": "system",
                "content": (
                    "You are a lead synthesis agent. "
                    "You have been provided segment-by-segment analysis outputs from sub-agents. "
                    "Synthesize these segment summaries into a single, cohesive, well-structured "
                    "final document analysis report. Use clear headers, bullet points, and key takeaways."
                ),
            },
            {
                "role": "user",
                "content": f"User Request: {prompt}\n\nSub-Agent Segment Summaries:\n{combined_summaries}",
            },
        ]

        reduce_response = await _async_client.chat(
            model=settings.LLM_MODEL,
            messages=reduce_messages,
            options={"temperature": 0.0, "num_predict": 1024, "num_ctx": 8192},
        )
        final_analysis = clean_llm_response(reduce_response["message"]["content"])

    return {
        "filename": filename,
        "analysis": final_analysis,
        "total_chunks_analyzed": len(chunks),
        "batches_processed": total_batches,
        "max_concurrent_workers": MAX_CONCURRENT_WORKERS,
    }
