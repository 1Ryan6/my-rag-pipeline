import streamlit as st
from components.chat import render_chat
from components.chat_manager import render_chat_manager
from components.uploader import render_uploader

# Must be the first Streamlit command
st.set_page_config(
    page_title="Personal RAG Assistant",
    page_icon="▣",
    layout="wide",
    initial_sidebar_state="expanded",
)

# High-contrast brutalist CSS.
# Most colors are now handled safely by .streamlit/config.toml
# This CSS only enforces sharp corners, fonts, and borders.
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Inter:wght@400;500;600&display=swap');

    /* ── RESET & BASE ─────────────────────────────────────────────── */
    :root {
        --border-dim: #333333;
        --border: #ffffff;
        --accent: #10B981;
    }

    /* Kill Streamlit chrome */
    #MainMenu, footer { display: none !important; }
    .stDeployButton { display: none !important; }

    /* ── TYPOGRAPHY ───────────────────────────────────────────────── */
    .stApp {
        font-family: 'Inter', sans-serif;
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: 'Space Mono', monospace !important;
        letter-spacing: -0.02em;
    }

    p, li, span, label, div {
        font-family: 'Inter', sans-serif;
    }

    /* Override Streamlit's default markdown font for code */
    code {
        font-family: 'Space Mono', monospace !important;
    }

    /* ── BRUTALIST SHARP CORNERS (No rounding anywhere) ────────────── */
    div[data-testid="stChatMessage"],
    div[data-testid="stChatInput"],
    div[data-testid="stFileUploader"],
    button[kind="primary"],
    button[kind="secondary"],
    div[data-baseweb="input"],
    div[data-baseweb="toast"] {
        border-radius: 0 !important;
    }

    /* ── CUSTOM BORDERS ───────────────────────────────────────────── */
    
    /* Sidebar border */
    [data-testid="stSidebar"] {
        border-right: 1px solid var(--border) !important;
    }

    /* File uploader outline */
    [data-testid="stFileUploader"] {
        border: 1px solid var(--border-dim);
    }
    [data-testid="stFileUploader"]:hover {
        border-color: var(--accent);
    }

    /* Chat Messages */
    [data-testid="stChatMessage"] {
        border: 1px solid var(--border-dim);
        border-left: 3px solid var(--border-dim);
        margin-bottom: 0.5rem;
    }

    /* Highlight User messages with emerald green */
    [data-testid="stChatMessage"][data-testid*="user"],
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        border-left: 3px solid var(--accent) !important;
        background-color: #050505 !important;
    }

    /* Chat Input */
    [data-testid="stChatInput"] {
        border: 1px solid var(--border-dim) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border: 1px solid var(--accent) !important;
    }

    /* ── CUSTOM APP TEXT ELEMENTS ─────────────────────────────────── */
    .app-title {
        font-family: 'Space Mono', monospace;
        font-size: 2rem;
        font-weight: 700;
        letter-spacing: -0.04em;
        border-bottom: 2px solid var(--border);
        padding-bottom: 0.75rem;
        margin-bottom: 0.25rem;
    }

    .app-subtitle {
        font-family: 'Inter', sans-serif;
        font-size: 0.9rem;
        color: #888888;
        margin-top: 0;
        margin-bottom: 2rem;
    }

    .sidebar-heading {
        font-family: 'Space Mono', monospace;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #888888;
        margin-bottom: 1rem;
    }

    /* ── DIVIDERS ─────────────────────────────────────────────────── */
    hr {
        border-bottom-color: var(--border-dim) !important;
    }

</style>
""",
    unsafe_allow_html=True,
)

# ── MAIN LAYOUT ───────────────────────────────────────────────────────────────
st.markdown('<p class="app-title">▣ Personal RAG Assistant</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="app-subtitle">Local document intelligence. No cloud. No compromise.</p>',
    unsafe_allow_html=True,
)

with st.sidebar:
    render_chat_manager()
    st.divider()
    st.markdown('<p class="sidebar-heading">Knowledge Base</p>', unsafe_allow_html=True)
    render_uploader()
    st.divider()
    st.markdown(
        "<span style='font-size:0.78rem; color:#555;'>Backend must be running on <code style='color:#888;'>localhost:8000</code></span>",
        unsafe_allow_html=True,
    )

# Render Chat Interface
render_chat()
