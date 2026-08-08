import os
import sys

import pytest

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backend"))
)

from services.llm import generate_response


@pytest.mark.integration
def test_real_llm_generation():
    """
    This test actually hits the local Ollama daemon to ensure the model harness
    is working and parsing our strict <scratchpad> instructions.

    WARNING: This test will fail if 'ollama' is not running locally with the 'gemma4' model.
    """
    context = (
        "The OmniRAG platform is a secure, local knowledge assistant built in 2026."
    )
    query = "When was OmniRAG built?"

    answer = generate_response(query, context)

    assert "2026" in answer
    assert "<scratchpad>" not in answer


@pytest.mark.integration
def test_hallucination_refusal():
    """
    Test that the LLM obeys the strict refusal instruction when the context
    has nothing to do with the question.
    """
    context = "The quick brown fox jumps over the lazy dog."
    query = "How do you build a rocket engine?"

    answer = generate_response(query, context)

    # The system prompt dictates exactly this response string
    expected_refusal = (
        "The provided document does not contain the answer to this question."
    )
    assert expected_refusal in answer


@pytest.mark.integration
def test_real_llm_analysis():
    """
    Test the full document analysis endpoint harness.
    """
    from backend.services.llm import analyze_document

    context = "Section 1: The architecture uses FastAPI. Section 2: The frontend uses Streamlit. Section 3: The model is Gemma 4."
    prompt = "What are the three main technical stack components mentioned?"

    analysis = analyze_document(prompt, context)

    assert "FastAPI" in analysis
    assert "Streamlit" in analysis
    assert "Gemma 4" in analysis
