import re

import ollama
from core.config import settings


def clean_llm_response(raw_text: str) -> str:
    # Use regex to remove everything between <scratchpad> and </scratchpad>, including the tags
    cleaned = re.sub(r"<scratchpad>.*?</scratchpad>", "", raw_text, flags=re.DOTALL)
    # Also remove any unclosed scratchpad if the token limit cut the response off
    cleaned = re.sub(r"<scratchpad>.*$", "", cleaned, flags=re.DOTALL)
    # Strip any leading/trailing whitespace that might be left over
    return cleaned.strip()


def generate_response(query: str, context: str) -> str:
    # 1. The Strict System Prompt
    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict and analytical document retrieval assistant. "
                "You must base your answers SOLELY on the provided Context. "
                "You are STRICTLY FORBIDDEN from using outside knowledge to deduce or invent concepts. "
                "If the Context is completely irrelevant to the prompt, output exactly: "
                "'The provided document does not contain the answer to this question.'\n\n"
                "CRITICAL INSTRUCTION: Before providing your final answer, you MUST write out your "
                "step-by-step reasoning inside <scratchpad>...</scratchpad> tags. Keep this reasoning "
                "extremely brief and concise to conserve processing time. "
                "Only output your final answer outside of the tags."
            ),
        },
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]

    response = ollama.chat(
        model=settings.LLM_MODEL,
        messages=messages,
        options={
            "temperature": 0.0,
            "num_predict": 1024,
        },
    )

    raw_response = response["message"]["content"]
    return clean_llm_response(raw_response)


def analyze_document(prompt: str, context: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict document analysis assistant. "
                "You must base your analysis SOLELY on the provided Context. "
                "You are STRICTLY FORBIDDEN from using outside knowledge or analytical deduction "
                "to invent concepts, facts, or topics that are not explicitly stated in the Context."
            ),
        },
        {"role": "user", "content": f"Context:\n{context}\n\nTask: {prompt}"},
    ]

    response = ollama.chat(
        model=settings.LLM_MODEL,
        messages=messages,
        options={
            "temperature": 0.0,
            "num_predict": 1024,
        },
    )

    return response["message"]["content"]
