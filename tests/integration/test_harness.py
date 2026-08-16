import os
import sys

import pytest

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../backend"))
)

from services.llm import analyze_document, generate_response


@pytest.mark.integration
def test_real_llm_generation():
    """
    This test actually hits the local Ollama daemon to ensure the model harness
    is working and parsing our strict <scratchpad> instructions.

    WARNING: This test will fail if 'ollama' is not running locally with the 'gemma4' model.
    """
    context_chunks = [
        (
            "The Personal RAG Assistant platform is a secure, local knowledge assistant built in 2026.",
            "test_doc.pdf",
        )
    ]
    query = "When was Personal RAG Assistant built?"

    answer, _sources, _ = generate_response(query, context_chunks)

    assert "2026" in answer
    assert "Personal RAG Assistant" in answer or "knowledge assistant" in answer


@pytest.mark.integration
def test_hallucination_refusal():
    """
    Tests that the system refuses to answer questions outside the provided context chunks.
    This relies on the system prompt instructions enforced in llm.py.
    """
    context_chunks = [
        (
            "The Personal RAG Assistant platform is a secure, local knowledge assistant built in 2026.",
            "test_doc.pdf",
        )
    ]
    query = "How do you build a rocket engine?"

    answer, _sources, _ = generate_response(query, context_chunks)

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
    context = "Section 1: The architecture uses FastAPI. Section 2: The frontend uses Streamlit. Section 3: The model is Gemma 4."
    prompt = "What are the three main technical stack components mentioned?"

    analysis, _ = analyze_document(prompt, context)

    assert "FastAPI" in analysis
    assert "Streamlit" in analysis
    assert "Gemma 4" in analysis
