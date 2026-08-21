import asyncio
import json
import re

import ollama
from core.config import settings


def classify_query_intent(query: str, available_files: list[str]) -> dict:
    """
    Pre-flight LLM call that classifies the user's query as either a targeted
    search or a full document analysis.

    Returns a dict with:
        intent: "search" | "analyze"
        target_filename: str | None  (only set for "analyze" intent)
    """
    files_list = (
        ", ".join(f'"{f}"' for f in available_files) if available_files else "none"
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a query intent classifier. Given a user question and a list of available "
                "document filenames, you must decide whether the question requires:\n"
                "  - 'analyze': requires reading the entire document to synthesize, count, list, or aggregate information (e.g., 'Summarize', 'How many X are there?', 'List all Y', 'Explain everything in')\n"
                "  - 'search': a targeted lookup of a specific fact in a specific location (e.g., 'What is X?', 'Find the definition of Y')\n\n"
                "You MUST respond with ONLY valid JSON in this exact format:\n"
                '{"intent": "search" | "analyze", "target_filename": "<exact filename from the list, or null>"}\n\n'
                "Rules:\n"
                "- If intent is 'analyze', set target_filename to the most relevant filename from the list.\n"
                "- If intent is 'analyze' but no specific file is mentioned and there is only one file, use that file.\n"
                "- If intent is 'analyze' but no specific file can be determined, set target_filename to null.\n"
                "- If intent is 'search', always set target_filename to null.\n"
                "- Do NOT output anything other than the JSON object."
            ),
        },
        {
            "role": "user",
            "content": f"Available documents: [{files_list}]\n\nUser question: {query}",
        },
    ]

    response = ollama.chat(
        model=settings.LLM_MODEL,
        messages=messages,
        format="json",
        options={"temperature": 0.0, "num_predict": 128},
    )

    try:
        result = json.loads(response["message"]["content"])
        intent = result.get("intent", "search")
        target_filename = result.get("target_filename")
        # Validate intent is one of the two expected values
        if intent not in ("search", "analyze"):
            intent = "search"
        return {"intent": intent, "target_filename": target_filename}
    except (json.JSONDecodeError, KeyError):
        # Safe fallback: if classification fails, default to standard search
        return {"intent": "search", "target_filename": None}


# ── CONFIGURATION CONSTANTS ──────────────────────────────────────────────────
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_PREDICT_TOKENS = 8192
DEFAULT_CONTEXT_WINDOW = 16384
UNLIMITED_PREDICT_TOKENS = -1
ANALYZE_CONTEXT_WINDOW = 16384
NANOSECONDS_TO_MS = 1e6


def clean_llm_response(raw_text: str) -> str:
    print(f"RAW LLM RESPONSE: {raw_text!r}")
    # Use regex to remove everything between <scratchpad> or <think> and their closing tags
    cleaned = re.sub(r"<(scratchpad|think)>.*?</\1>", "", raw_text, flags=re.DOTALL)
    # Also remove any unclosed tags if the token limit cut the response off
    cleaned = re.sub(r"<(scratchpad|think)>.*$", "", cleaned, flags=re.DOTALL)
    cleaned = cleaned.strip()

    # If the model put its entire response inside the tag (or didn't close it),
    # fallback to returning the tag content or raw text rather than an empty string.
    if not cleaned and raw_text:
        match = re.search(
            r"<(?:scratchpad|think)>(.*?)(?:</(?:scratchpad|think)>|$)",
            raw_text,
            flags=re.DOTALL,
        )
        if match and match.group(1).strip():
            return match.group(1).strip()
        return raw_text.strip()

    return cleaned


def generate_response(
    query: str, context_chunks: list[tuple[str, str]]
) -> tuple[str, list[str], dict]:
    tagged_context = "\n\n".join(
        f"[Source: {source}]\n{text}" for text, source in context_chunks
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a strict and analytical document retrieval assistant. "
                "You must base your answers SOLELY on the provided Context. "
                "You are STRICTLY FORBIDDEN from using outside knowledge to deduce or invent concepts. "
                "Each context chunk is prefixed with [Source: filename]. "
                "You MUST cite your claims inline using the exact format [Source: filename]. "
                "If the Context is completely irrelevant to the prompt, output exactly: "
                "'The provided document does not contain the answer to this question.'\n\n"
                "CRITICAL INSTRUCTION: Before providing your final answer, you MUST write out your "
                "step-by-step reasoning inside <scratchpad>...</scratchpad> tags. Keep this reasoning "
                "extremely brief and concise to conserve processing time. "
                "Only output your final answer outside of the tags."
            ),
        },
        {"role": "user", "content": f"Context:\n{tagged_context}\n\nQuestion: {query}"},
    ]

    response = ollama.chat(
        model=settings.LLM_MODEL,
        messages=messages,
        options={
            "temperature": DEFAULT_TEMPERATURE,
            "num_predict": DEFAULT_MAX_PREDICT_TOKENS,
            "num_ctx": DEFAULT_CONTEXT_WINDOW,
        },
    )

    msg = response["message"]
    raw_content = (
        msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
    )
    thinking = (
        msg.get("thinking", "")
        if isinstance(msg, dict)
        else getattr(msg, "thinking", "")
    )
    raw_response = (
        raw_content if raw_content and raw_content.strip() else (thinking or "")
    )
    cleaned_response = clean_llm_response(raw_response)

    # Extract only the sources actually cited by the LLM in its response
    cited_sources = set(re.findall(r"\[Source:\s*(.+?)\]", cleaned_response))
    display_response = re.sub(r"\s*\[Source:\s*.+?\]", "", cleaned_response)

    prompt_tokens = response.get("prompt_eval_count", 0)
    eval_tokens = response.get("eval_count", 0)

    debug_info = {
        "max_tokens_allowed": DEFAULT_MAX_PREDICT_TOKENS,
        "prompt_eval_count": prompt_tokens,
        "eval_count": eval_tokens,
        "total_tokens_used": prompt_tokens + eval_tokens,
        "done_reason": response.get("done_reason", "unknown"),
        "total_duration_ms": response.get("total_duration", 0) / NANOSECONDS_TO_MS
        if response.get("total_duration")
        else 0,
        "load_duration_ms": response.get("load_duration", 0) / NANOSECONDS_TO_MS
        if response.get("load_duration")
        else 0,
        "prompt_eval_duration_ms": response.get("prompt_eval_duration", 0)
        / NANOSECONDS_TO_MS
        if response.get("prompt_eval_duration")
        else 0,
        "eval_duration_ms": response.get("eval_duration", 0) / NANOSECONDS_TO_MS
        if response.get("eval_duration")
        else 0,
    }

    # If the model didn't cite anything, return no sources
    return display_response, sorted(cited_sources), debug_info


_async_ollama = ollama.AsyncClient()

MAX_TOOL_ROUNDS = 5  # guard against infinite tool-call loops


async def generate_response_with_mcp(
    query: str,
    context_chunks: list[tuple[str, str]],
) -> tuple[str, list[str], dict]:
    """
    Async variant of generate_response that injects FileSystem MCP tools.

    If the MCP client is not running (e.g. during unit tests), falls back
    transparently to the plain synchronous generate_response path.

    Tool-call loop:
        1. Send the user prompt + RAG context to Ollama with MCP tools attached.
        2. If the model returns a tool_call (e.g. read_file), execute it via
           the MCP client and append the result as a "tool" role message.
        3. Re-prompt Ollama with the enriched history until it returns a plain
           text answer or MAX_TOOL_ROUNDS is exhausted.
    """
    # Lazy import to avoid circular dependency at module load time
    from services.mcp_client import mcp_client

    if mcp_client is None:
        # MCP not available — fall back to synchronous RAG-only path
        return await asyncio.get_event_loop().run_in_executor(
            None, generate_response, query, context_chunks
        )

    tools = await mcp_client.get_tools()

    tagged_context = "\n\n".join(
        f"[Source: {source}]\n{text}" for text, source in context_chunks
    )

    messages: list[dict] = [
        {
            "role": "system",
            "content": (
                "You are a strict and analytical document retrieval assistant. "
                "You must base your answers SOLELY on the provided Context. "
                "You are STRICTLY FORBIDDEN from using outside knowledge to deduce or invent concepts. "
                "Each context chunk is prefixed with [Source: filename]. "
                "You MUST cite your claims inline using the exact format [Source: filename]. "
                "If the Context is completely irrelevant to the prompt AND you cannot use "
                "an available file tool to find the answer, output exactly: "
                "'The provided document does not contain the answer to this question.'\n\n"
                "CRITICAL INSTRUCTION: Before providing your final answer, you MUST write out your "
                "step-by-step reasoning inside <scratchpad>...</scratchpad> tags. Keep this reasoning "
                "extremely brief and concise to conserve processing time. "
                "Only output your final answer outside of the tags."
            ),
        },
        {
            "role": "user",
            "content": f"Context:\n{tagged_context}\n\nQuestion: {query}",
        },
    ]

    response = None
    for _ in range(MAX_TOOL_ROUNDS):
        response = await _async_ollama.chat(
            model=settings.LLM_MODEL,
            messages=messages,
            tools=tools,
            options={
                "temperature": DEFAULT_TEMPERATURE,
                "num_predict": DEFAULT_MAX_PREDICT_TOKENS,
                "num_ctx": DEFAULT_CONTEXT_WINDOW,
            },
        )

        msg = response["message"]
        tool_calls = (
            msg.get("tool_calls")
            if isinstance(msg, dict)
            else getattr(msg, "tool_calls", None)
        )

        if not tool_calls:
            # Model returned a plain text answer — exit the loop
            break

        # Append the assistant's tool-call message to history
        messages.append({"role": "assistant", "content": "", "tool_calls": tool_calls})

        # Execute each requested tool and append results
        for tc in tool_calls:
            fn = tc["function"] if isinstance(tc, dict) else tc.function
            tool_name = fn["name"] if isinstance(fn, dict) else fn.name
            tool_args = fn["arguments"] if isinstance(fn, dict) else fn.arguments
            if isinstance(tool_args, str):
                tool_args = json.loads(tool_args)

            tool_result = await mcp_client.call_tool(tool_name, tool_args)
            messages.append({"role": "tool", "content": tool_result})

    # Extract final text from last response
    msg = response["message"]
    raw_content = (
        msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
    )
    thinking = (
        msg.get("thinking", "")
        if isinstance(msg, dict)
        else getattr(msg, "thinking", "")
    )
    raw_response = (
        raw_content if raw_content and raw_content.strip() else (thinking or "")
    )
    cleaned_response = clean_llm_response(raw_response)

    cited_sources = set(re.findall(r"\[Source:\s*(.+?)\]", cleaned_response))
    display_response = re.sub(r"\s*\[Source:\s*.+?\]", "", cleaned_response)

    prompt_tokens = response.get("prompt_eval_count", 0)
    eval_tokens = response.get("eval_count", 0)

    debug_info = {
        "max_tokens_allowed": DEFAULT_MAX_PREDICT_TOKENS,
        "prompt_eval_count": prompt_tokens,
        "eval_count": eval_tokens,
        "total_tokens_used": prompt_tokens + eval_tokens,
        "done_reason": response.get("done_reason", "unknown"),
        "total_duration_ms": response.get("total_duration", 0) / NANOSECONDS_TO_MS
        if response.get("total_duration")
        else 0,
        "load_duration_ms": response.get("load_duration", 0) / NANOSECONDS_TO_MS
        if response.get("load_duration")
        else 0,
        "prompt_eval_duration_ms": response.get("prompt_eval_duration", 0)
        / NANOSECONDS_TO_MS
        if response.get("prompt_eval_duration")
        else 0,
        "eval_duration_ms": response.get("eval_duration", 0) / NANOSECONDS_TO_MS
        if response.get("eval_duration")
        else 0,
        "mcp_tool_rounds": len([m for m in messages if m.get("role") == "tool"]),
    }

    return display_response, sorted(cited_sources), debug_info


def analyze_document(prompt: str, context: str) -> tuple[str, dict]:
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
            "temperature": DEFAULT_TEMPERATURE,
            "num_ctx": ANALYZE_CONTEXT_WINDOW,
            "num_predict": UNLIMITED_PREDICT_TOKENS,
        },
    )

    prompt_tokens = response.get("prompt_eval_count", 0)
    eval_tokens = response.get("eval_count", 0)

    debug_info = {
        "max_tokens_allowed": UNLIMITED_PREDICT_TOKENS,
        "prompt_eval_count": prompt_tokens,
        "eval_count": eval_tokens,
        "total_tokens_used": prompt_tokens + eval_tokens,
        "done_reason": response.get("done_reason", "unknown"),
        "total_duration_ms": response.get("total_duration", 0) / NANOSECONDS_TO_MS
        if response.get("total_duration")
        else 0,
        "load_duration_ms": response.get("load_duration", 0) / NANOSECONDS_TO_MS
        if response.get("load_duration")
        else 0,
        "prompt_eval_duration_ms": response.get("prompt_eval_duration", 0)
        / NANOSECONDS_TO_MS
        if response.get("prompt_eval_duration")
        else 0,
        "eval_duration_ms": response.get("eval_duration", 0) / NANOSECONDS_TO_MS
        if response.get("eval_duration")
        else 0,
    }

    msg = response["message"]
    raw_content = (
        msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
    )
    thinking = (
        msg.get("thinking", "")
        if isinstance(msg, dict)
        else getattr(msg, "thinking", "")
    )
    raw_response = (
        raw_content if raw_content and raw_content.strip() else (thinking or "")
    )
    cleaned_analysis = clean_llm_response(raw_response)

    return cleaned_analysis, debug_info
