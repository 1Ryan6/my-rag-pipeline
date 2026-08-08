import streamlit as st
from utils.api_client import upload_pdfs


def render_uploader():
    st.markdown("### Document Base")
    st.caption("Upload PDFs to build your knowledge base.")

    uploaded_files = st.file_uploader(
        "Choose PDF files",
        type="pdf",
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files:
        if st.button("Vectorize Documents", type="primary", use_container_width=True):
            with st.spinner("Processing and vectorizing documents..."):
                try:
                    result = upload_pdfs(uploaded_files)
                    st.success(
                        f"Successfully processed {len(uploaded_files)} documents!"
                    )
                except Exception as e:
                    st.error(f"Error uploading documents: {e!s}")
