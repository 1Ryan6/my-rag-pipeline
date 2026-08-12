import streamlit as st
from utils.api_client import create_chat, delete_chat, list_chats


def render_chat_manager():
    """Renders the chat session list and controls in the sidebar."""
    col_heading, col_new = st.columns([3, 1])
    with col_heading:
        st.markdown("#### Chats")
    with col_new:
        if st.button("＋", key="new_chat_btn", help="New chat"):
            try:
                chat = create_chat("New Chat")
                st.session_state.active_chat_id = chat["id"]
                st.session_state.messages = []
                st.rerun()
            except Exception as e:
                st.error(f"Could not create chat: {e!s}")

    try:
        chats = list_chats()
    except Exception:
        st.caption("_(Backend offline)_")
        return

    if not chats:
        st.caption("No chats yet. Press ＋ to start.")
        return

    for chat in chats:
        col_title, col_del = st.columns([4, 1])
        with col_title:
            if st.button(
                chat["title"],
                key=f"chat_select_{chat['id']}",
                use_container_width=True,
            ):
                if st.session_state.get("active_chat_id") != chat["id"]:
                    st.session_state.active_chat_id = chat["id"]
                    st.session_state.messages = []
                    st.rerun()
        with col_del:
            if st.button("✕", key=f"chat_del_{chat['id']}", help="Delete chat"):
                try:
                    delete_chat(chat["id"])
                    if st.session_state.get("active_chat_id") == chat["id"]:
                        st.session_state.active_chat_id = None
                        st.session_state.messages = []
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to delete: {e!s}")
