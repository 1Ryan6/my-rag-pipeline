from unittest.mock import AsyncMock, patch

import pytest
from services.agent import MAX_CONCURRENT_WORKERS, run_sequential_analysis


@pytest.mark.asyncio
async def test_run_sequential_analysis_success():
    """
    Tests run_sequential_analysis with mocked database chunks and mocked AsyncClient.
    Verifies batching, Map-Reduce flow, and return metadata structure.
    """
    fake_chunks = [f"Chunk content number {i}" for i in range(10)]

    mock_chat_response = {
        "message": {
            "content": "<think>Processing segment</think>Extracted key takeaways."
        }
    }

    with (
        patch("services.agent.get_all_documents_by_source", return_value=fake_chunks),
        patch(
            "services.agent._async_client.chat",
            new_callable=AsyncMock,
            return_value=mock_chat_response,
        ) as mock_chat,
    ):
        result = await run_sequential_analysis(
            filename="sample_doc.pdf", prompt="Summarize key facts", batch_size=4
        )

        assert result["filename"] == "sample_doc.pdf"
        assert result["total_chunks_analyzed"] == 10
        # 10 chunks with batch_size=4 -> ceil(10/4) = 3 batches
        assert result["batches_processed"] == 3
        assert result["max_concurrent_workers"] == MAX_CONCURRENT_WORKERS
        assert "Extracted key takeaways." in result["analysis"]

        # 3 Map phase chat calls + 1 Reduce phase chat call = 4 total calls
        assert mock_chat.call_count == 4


@pytest.mark.asyncio
async def test_run_sequential_analysis_not_found():
    """Tests that run_sequential_analysis raises ValueError when file doesn't exist."""
    with (
        patch("services.agent.get_all_documents_by_source", return_value=[]),
        pytest.raises(ValueError, match="No document found in database"),
    ):
        await run_sequential_analysis(filename="nonexistent.pdf", prompt="Summarize")


@pytest.mark.asyncio
async def test_run_sequential_analysis_single_batch():
    """Tests single batch execution where Reduce phase is skipped."""
    fake_chunks = ["Single chunk content"]
    mock_chat_response = {"message": {"content": "Direct single summary."}}

    with (
        patch("services.agent.get_all_documents_by_source", return_value=fake_chunks),
        patch(
            "services.agent._async_client.chat",
            new_callable=AsyncMock,
            return_value=mock_chat_response,
        ) as mock_chat,
    ):
        result = await run_sequential_analysis(
            filename="small_doc.pdf", prompt="Summarize", batch_size=4
        )

        assert result["batches_processed"] == 1
        assert result["analysis"] == "Direct single summary."
        # Only 1 Map call, no Reduce call needed
        assert mock_chat.call_count == 1
