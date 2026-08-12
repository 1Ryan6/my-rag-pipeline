import streamlit as st
from utils.api_client import (
    delete_document,
    list_documents,
    upload_pdfs,
)


def render_uploader():
    st.markdown("#### Upload Documents")
    st.caption("Add PDFs to your knowledge base.")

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
                    upload_pdfs(uploaded_files)
                    st.success(
                        f"Successfully processed {len(uploaded_files)} document(s)!"
                    )
                    st.rerun()
                except Exception as e:
                    st.error(f"Error uploading documents: {e!s}")

    st.divider()

    st.markdown("#### Library")

    try:
        docs = list_documents()
    except Exception:
        docs = []
        st.caption("_(Backend offline — cannot load library)_")

    if not docs:
        st.caption("No documents indexed yet.")
    else:
        for doc in docs:
            col_name, col_del = st.columns([4, 1])
            with col_name:
                st.markdown(
                    f"<span style='font-size:0.82rem; color:#ccc;'>📄 {doc}</span>",
                    unsafe_allow_html=True,
                )
            with col_del:
                if st.button("✕", key=f"del_{doc}", help=f"Remove {doc}"):
                    try:
                        delete_document(doc)
                        st.toast(f"Removed '{doc}'", icon="🗑️")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to delete: {e!s}")

