import streamlit as st
from components.chat import render_chat
from components.uploader import render_uploader

# Must be the first Streamlit command
st.set_page_config(
    page_title="Transfer Oracle",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for beautiful UI
st.markdown(
    """
<style>
    /* Modern sleek aesthetics */
    :root {
        --primary-color: #3b82f6;
        --background-color: #0f172a;
        --text-color: #f8fafc;
    }
    
    .stApp {
        background-color: #0f172a;
        color: #f8fafc;
    }
    
    [data-testid="stSidebar"] {
        background-color: #1e293b;
        border-right: 1px solid #334155;
    }
    
    h1, h2, h3 {
        color: #e2e8f0 !important;
        font-family: 'Inter', sans-serif;
    }
    
    .stButton>button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease-in-out;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    
    .stChatMessage {
        background-color: #1e293b;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1rem;
        border: 1px solid #334155;
    }
    
    .stChatMessage[data-testid="stChatMessage"]:nth-child(even) {
        background-color: #0f172a;
        border: 1px solid #334155;
    }
    
    .stChatInputContainer {
        padding-bottom: 2rem;
    }
    
    /* Glowing text effect for title */
    .title-glow {
        text-shadow: 0 0 10px rgba(59, 130, 246, 0.5), 0 0 20px rgba(59, 130, 246, 0.3);
        color: #60a5fa !important;
        font-weight: 800;
    }
</style>
""",
    unsafe_allow_html=True,
)

# Main App Layout
st.markdown('<h1 class="title-glow">🔮 OmniRAG</h1>', unsafe_allow_html=True)
st.markdown(
    "<p style='color: #94a3b8; font-size: 1.1rem; margin-top: -15px;'>Your secure, generalized local knowledge assistant.</p>",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        '<h2 style="color: #60a5fa !important;">Knowledge Settings</h2>',
        unsafe_allow_html=True,
    )
    st.divider()
    render_uploader()

    st.divider()
    st.info(
        "💡 **Tip**: Ensure your backend API is running on localhost:8000 for the app to function properly."
    )

# Render Chat Interface
render_chat()
