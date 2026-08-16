import base64

import fitz
import streamlit as st
from utils.api_client import (
    delete_document,
    get_document_text,
    get_raw_document_bytes,
    list_documents,
    upload_pdfs,
)


def render_pdf_preview(pdf_bytes: bytes, height: int = 350):
    """Renders visual PDF viewer using base64 data URI in an HTML iframe (Mac Preview style)."""
    base64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")
    pdf_html = f"""
        <iframe 
            src="data:application/pdf;base64,{base64_pdf}" 
            width="100%" 
            height="{height}px" 
            type="application/pdf"
            style="border: 1px solid #333333; border-radius: 4px;"
        >
        </iframe>
    """
    st.markdown(pdf_html, unsafe_allow_html=True)


if hasattr(st, "dialog"):

    @st.dialog("⛶ Fullscreen PDF Viewer", width="large")
    def show_fullscreen_pdf_dialog(pdf_bytes: bytes, filename: str):
        st.caption(f"Viewing `{filename}` in fullscreen modal view.")
        render_pdf_preview(pdf_bytes, height=750)

else:

    def show_fullscreen_pdf_dialog(pdf_bytes: bytes, filename: str):
        st.session_state.fs_doc_bytes = pdf_bytes
        st.session_state.fs_doc_name = filename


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
        st.markdown("##### 🔍 Selected Files Preview")
        for file in uploaded_files:
            file_bytes = file.getvalue()
            size_kb = len(file_bytes) / 1024
            try:
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                page_count = len(doc)
                extracted_text = "".join(page.get_text() for page in doc)
            except Exception:
                page_count = 0
                extracted_text = ""

            with st.expander(
                f"📄 {file.name} ({page_count} page(s), {size_kb:.1f} KB)",
                expanded=False,
            ):
                tab_pdf, tab_text = st.tabs(["📄 Visual PDF", "📝 Extracted Text"])
                with tab_pdf:
                    if st.button(
                        "⛶ Expand Fullscreen",
                        key=f"fs_pre_{file.name}",
                        use_container_width=True,
                    ):
                        show_fullscreen_pdf_dialog(file_bytes, file.name)
                    render_pdf_preview(file_bytes, height=350)

                with tab_text:
                    if extracted_text.strip():
                        st.caption(f"**Pre-vectorization text for `{file.name}`:**")
                        st.markdown(
                            f"""
                            <div style="
                                background-color: #111111;
                                border: 1px solid #333333;
                                padding: 10px;
                                max-height: 250px;
                                overflow-y: auto;
                                font-family: system-ui, sans-serif;
                                font-size: 0.8rem;
                                line-height: 1.5;
                                color: #d0d0d0;
                                white-space: pre-wrap;
                                word-break: break-word;
                            ">
                                {extracted_text}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.warning(
                            "No extractable text layer found in this PDF (it may be a scanned image or handwritten)."
                        )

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
            col_name, col_prev, col_del = st.columns([3, 1, 1])
            with col_name:
                st.markdown(
                    f"<span style='font-size:0.82rem; color:#ccc;'>{doc}</span>",
                    unsafe_allow_html=True,
                )
            with col_prev:
                if st.button("📖", key=f"prev_{doc}", help=f"Read document: {doc}"):
                    if st.session_state.get("preview_doc") == doc:
                        st.session_state.preview_doc = None
                    else:
                        st.session_state.preview_doc = doc
                    st.rerun()

            with col_del:
                if st.button("✕", key=f"del_{doc}", help=f"Remove {doc}"):
                    try:
                        delete_document(doc)
                        if st.session_state.get("preview_doc") == doc:
                            st.session_state.preview_doc = None
                        st.toast(f"Removed '{doc}'", icon="🗑️")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to delete: {e!s}")

    # ── HUMAN-READABLE DOCUMENT PREVIEW PANEL ─────────────────────────
    if st.session_state.get("preview_doc"):
        target_doc = st.session_state.preview_doc
        st.divider()
        st.markdown(f"##### 📖 Document Reader: `{target_doc}`")

        col_close, col_dl = st.columns([1, 1])
        with col_close:
            if st.button("Dismiss", key="dismiss_prev", use_container_width=True):
                st.session_state.preview_doc = None
                st.rerun()

        with col_dl:
            try:
                raw_bytes = get_raw_document_bytes(target_doc)
                st.download_button(
                    label="⬇️ Download PDF",
                    data=raw_bytes,
                    file_name=target_doc,
                    mime="application/pdf",
                    key=f"dl_{target_doc}",
                    use_container_width=True,
                )
            except Exception:
                st.caption("_(PDF download unavailable)_")

        tab_view_pdf, tab_view_text = st.tabs(
            ["📄 Visual PDF View", "📝 Extracted Text View"]
        )

        with tab_view_pdf:
            try:
                raw_bytes = get_raw_document_bytes(target_doc)
                if st.button(
                    "⛶ Expand Fullscreen",
                    key=f"fs_post_{target_doc}",
                    use_container_width=True,
                ):
                    show_fullscreen_pdf_dialog(raw_bytes, target_doc)
                render_pdf_preview(raw_bytes, height=400)
            except Exception:
                st.info(
                    f"💡 Visual PDF preview is unavailable for `{target_doc}` because it was vectorized prior to enabling raw document storage. "
                    "You can view the full text under the **📝 Extracted Text View** tab, or re-upload the file to enable visual PDF previewing."
                )

        with tab_view_text, st.spinner("Loading document text..."):
            try:
                doc_info = get_document_text(target_doc)
                full_text = doc_info.get("full_text", "")
                st.caption(f"**Total Characters:** {len(full_text):,}")

                st.markdown(
                    f"""
                        <div style="
                            background-color: #111111;
                            border: 1px solid #333333;
                            padding: 14px;
                            max-height: 400px;
                            overflow-y: auto;
                            font-family: system-ui, -apple-system, sans-serif;
                            font-size: 0.85rem;
                            line-height: 1.6;
                            color: #e0e0e0;
                            white-space: pre-wrap;
                            word-break: break-word;
                        ">
                            {full_text}
                        </div>
                        """,
                    unsafe_allow_html=True,
                )
            except Exception as e:
                st.error(f"Failed to load document text: {e!s}")
