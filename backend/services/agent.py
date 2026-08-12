import asyncio

import ollama
from core.config import settings
from services.llm import clean_llm_response
from services.vector_db import get_all_documents_by_source


async def _analyze_chunk_batch(
    batch_index: int, total_batches: int, prompt: str, text_batch: str
) -> str:
    """
    Worker task ('Map' phase): Analyzes a batch of document chunks independently.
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

    # Run ollama call in a thread pool since client is synchronous
    loop = asyncio.get_running_loop()
    response = await loop.run_in_executor(
        None,
        lambda: ollama.chat(
            model=settings.LLM_MODEL,
            messages=messages,
            options={"temperature": 0.0, "num_predict": 512},
        ),
    )
    raw = response["message"]["content"]
    return clean_llm_response(raw)


async def run_parallel_analysis(
    filename: str, prompt: str, batch_size: int = 4
) -> dict:
    """
    Map-Reduce Orchestrator:
    1. Fetches all text chunks for the given filename from LanceDB.
    2. Batches chunks (e.g. 4 chunks per batch).
    3. Runs parallel sub-agent analysis on each batch (Map phase using asyncio.gather).
    4. Synthesizes all intermediate summaries into a final comprehensive analysis (Reduce phase).
    """
    chunks = get_all_documents_by_source(filename)
    if not chunks:
        raise ValueError(f"No document found in database with filename '{filename}'")

    # If document is small enough to fit in a single batch, single-pass it
    batches = []
    for i in range(0, len(chunks), batch_size):
        batches.append("\n\n".join(chunks[i : i + batch_size]))

    total_batches = len(batches)

    # MAP PHASE: Run sub-agent analysis in parallel across batches
    map_tasks = [
        _analyze_chunk_batch(idx, total_batches, prompt, batch_text)
        for idx, batch_text in enumerate(batches)
    ]
    intermediate_summaries = await asyncio.gather(*map_tasks)

    # REDUCE PHASE: Synthesize intermediate summaries
    if len(intermediate_summaries) == 1:
        final_analysis = intermediate_summaries[0]
    else:
        combined_summaries = "\n\n--- Segment Analysis ---\n\n".join(
            f"Segment {i + 1}:\n{summary}"
            for i, summary in enumerate(intermediate_summaries)
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a lead synthesis agent. "
                    "You have been provided segment-by-segment analysis outputs from sub-agents. "
                    "Synthesize these segment summaries into a single, cohesive, well-structured final document analysis report. "
                    "Use clear headers, bullet points, and key takeaways."
                ),
            },
            {
                "role": "user",
                "content": f"User Request: {prompt}\n\nSub-Agent Segment Summaries:\n{combined_summaries}",
            },
        ]

        loop = asyncio.get_running_loop()
        reduce_response = await loop.run_in_executor(
            None,
            lambda: ollama.chat(
                model=settings.LLM_MODEL,
                messages=messages,
                options={"temperature": 0.0, "num_predict": 1024},
            ),
        )
        final_analysis = clean_llm_response(reduce_response["message"]["content"])

    return {
        "filename": filename,
        "analysis": final_analysis,
        "total_chunks_analyzed": len(chunks),
        "parallel_batches_processed": total_batches,
    }
