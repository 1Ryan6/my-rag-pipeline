import streamlit as st
from utils.api_client import (
    get_chat_messages,
    post_message,
    query_rag,
)

_WELCOME = "Welcome to **Personal RAG Assistant**! Select a chat on the left or create a new one to get started."
_WINDOW = 4  # Number of recent messages to send to the LLM as history context


def _load_messages_from_db(chat_id: str):
    """Fetch persisted messages from backend and cache in session_state."""
    try:
        raw = get_chat_messages(chat_id)
        st.session_state.messages = [
            {"role": m["role"], "content": m["content"]} for m in raw
        ]
    except Exception:
        st.session_state.messages = []


def render_chat():
    active_id = st.session_state.get("active_chat_id")

    # No chat selected
    if not active_id:
        with st.chat_message("assistant"):
            st.markdown(_WELCOME)
        return

    # Load messages from DB if switching chats
    last_loaded = st.session_state.get("_loaded_chat_id")
    if last_loaded != active_id:
        _load_messages_from_db(active_id)
        st.session_state._loaded_chat_id = active_id

    messages = st.session_state.get("messages", [])

    # Render message history
    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Debug mode toggle
    debug_mode = st.toggle("🛠️ Enable Debug Mode", value=False)

    # Chat input
    if prompt := st.chat_input("Ask a question about your documents..."):
        # Persist and display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        try:
            post_message(active_id, "user", prompt)
        except Exception:  # noqa: S110
            pass  # Don't block UX on persistence failure

        with st.chat_message("user"):
            st.markdown(prompt)

        # Build sliding window context (last _WINDOW messages before this one)
        history_window = st.session_state.messages[-(_WINDOW + 1) : -1]

        # Stream assistant response
        with st.chat_message("assistant"):
            try:
                with st.spinner("Retrieving context and generating response..."):
                    result = query_rag(prompt, history=history_window)

                full_response = result.get("answer", "")
                sources = result.get("sources", [])
                context = result.get("context", [])
                debug_info = result.get("debug_info", {})

                st.markdown(full_response)

                if sources:
                    with st.expander("📄 Sources", expanded=False):
                        pills_html = " ".join(
                            f"<span style='"
                            f"display:inline-block;"
                            f"background:#10B981;"
                            f"color:#000;"
                            f"font-family:Space Mono,monospace;"
                            f"font-size:0.72rem;"
                            f"font-weight:700;"
                            f"padding:2px 8px;"
                            f"margin:2px;"
                            f"'>{src}</span>"
                            for src in sources
                        )
                        st.markdown(pills_html, unsafe_allow_html=True)

                if debug_mode and debug_info:
                    with st.expander("🛠️ Debug Info", expanded=True):
                        routing_mode = debug_info.get("routing_mode", "search")
                        mode_color = (
                            "#10B981" if routing_mode == "search" else "#F59E0B"
                        )
                        st.markdown(
                            f"**Query Router:** <span style='background:{mode_color};color:#000;"
                            f"font-family:Space Mono,monospace;font-size:0.72rem;font-weight:700;"
                            f"padding:2px 8px;'>{routing_mode.upper()}</span>",
                            unsafe_allow_html=True,
                        )
                        if routing_mode == "analyze":
                            st.write(
                                f"**Target Document:** {debug_info.get('target_filename')}"
                            )
                            st.write(
                                f"**Chunks Analyzed:** {debug_info.get('total_chunks_analyzed')}"
                            )
                        else:
                            st.write(
                                f"**Max Tokens Allowed:** {debug_info.get('max_tokens_allowed')}"
                            )
                            st.write(
                                f"**Tokens Used (Prompt + Eval):** {debug_info.get('total_tokens_used')} "
                                f"({debug_info.get('prompt_eval_count')} + {debug_info.get('eval_count')})"
                            )
                        st.write(
                            f"**Generated Tokens:** {debug_info.get('eval_count')}"
                        )
                        st.write(f"**Stop Reason:** {debug_info.get('done_reason')}")

                        st.write("**Latency Metrics:**")
                        st.write(
                            f"- Total: {debug_info.get('total_duration_ms', 0):.2f} ms"
                        )
                        st.write(
                            f"- Load: {debug_info.get('load_duration_ms', 0):.2f} ms"
                        )
                        st.write(
                            f"- Prompt Eval: {debug_info.get('prompt_eval_duration_ms', 0):.2f} ms"
                        )
                        st.write(
                            f"- Token Generation: {debug_info.get('eval_duration_ms', 0):.2f} ms"
                        )

                        st.write(f"**Chunks Retrieved:** {len(context)}")
                        st.write(f"**Sources Parsed:** {sources}")

                        st.json(debug_info)

                st.session_state.messages.append(
                    {"role": "assistant", "content": full_response}
                )
                try:
                    post_message(active_id, "assistant", full_response)
                except Exception:  # noqa: S110
                    pass
            except Exception as e:
                error_msg = f"Failed to communicate with backend: {e!s}"
                st.error(error_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg}
                )
