import pytest
import sys
import os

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
