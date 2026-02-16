"""
Streamlit UI for Investment Summary PDF validation.
Upload a PDF → LLM classifies errors → preview & download highlighted PDF.
"""

import tempfile
from pathlib import Path

import fitz
import streamlit as st

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from extract_text import extract_text
from llm_client import classify_investment_summary
from highlight_pdf import highlight_errors_in_pdf


def pdf_to_images(pdf_path: str, dpi: int = 150) -> list[bytes]:
    """Render each PDF page to PNG bytes for preview."""
    doc = fitz.open(pdf_path)
    images = []
    for page in doc:
        pix = page.get_pixmap(dpi=dpi)
        images.append(pix.tobytes(output="png"))
    doc.close()
    return images

st.set_page_config(
    page_title="PDF Document Auditor",
    page_icon="📄",
    layout="centered",
)

# Button colors: Analyze = blue/white, Download = black/white
st.markdown(
    """
    <style>
    /* Analyze button – blue and white */
    div[data-testid="stButton"] button {
        background-color: #0500FF !important;
        color: white !important;
        border: none !important;
    }
    div[data-testid="stButton"] button:hover {
        background-color: #0502B8 !important;
        color: white !important;
        border: none !important;
    }
    /* Download button – black and white */
    div[data-testid="stDownloadButton"] button {
        background-color: #000000 !important;
        color: white !important;
        border: none !important;
    }
    div[data-testid="stDownloadButton"] button:hover {
        background-color: #333333 !important;
        color: white !important;
        border: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📄 Investment Summary Auditor")
st.caption("Upload a PDF. We'll detect missing maturity date, client name mismatch, or wrong total and highlight them.")

# Clear previous results when a different file is uploaded (hide old PDF, delete its highlighted file)
def clear_analysis_state():
    old_path = st.session_state.pop("analysis_out_path", None)
    if old_path and Path(old_path).exists():
        try:
            Path(old_path).unlink()
        except OSError:
            pass
    st.session_state.pop("analysis_result", None)
    st.session_state.pop("analyzed_file_id", None)

uploaded = st.file_uploader("Choose a PDF", type=["pdf"], label_visibility="collapsed")

if uploaded:
    current_file_id = getattr(uploaded, "file_id", uploaded.name)
    if st.session_state.get("analyzed_file_id") and st.session_state.analyzed_file_id != current_file_id:
        clear_analysis_state()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded.read())
        tmp_path = tmp.name

    if st.button("Analyze", type="primary", use_container_width=True):
        with st.spinner("Extracting text and classifying..."):
            try:
                text = extract_text(tmp_path)
                result = classify_investment_summary(text)
                out_path = highlight_errors_in_pdf(tmp_path, result)
            except Exception as e:
                st.error(str(e))
                Path(tmp_path).unlink(missing_ok=True)
                st.stop()

        Path(tmp_path).unlink(missing_ok=True)
        st.session_state.analysis_result = result
        st.session_state.analysis_out_path = out_path
        st.session_state.analyzed_file_id = current_file_id
        st.rerun()

    # Show results only for the currently selected file (after analyze or from session)
    result = st.session_state.get("analysis_result")
    out_path = st.session_state.get("analysis_out_path")
    if result and out_path and st.session_state.get("analyzed_file_id") == current_file_id and Path(out_path).exists():
        # Classification result
        st.subheader("Classification")
        maturity = result.get("maturity_date", "")
        client = result.get("client_name", "")
        total = result.get("total", "")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Maturity date", maturity or "—")
            if maturity == "missing":
                st.caption("⚠️ Missing")
        with col2:
            st.metric("Client name", client or "—")
            if client == "inconsistent":
                st.caption("⚠️ Mismatch")
        with col3:
            st.metric("Total", total or "—")
            if total == "incorrect":
                st.caption("⚠️ Wrong sum")

        # Highlighted PDF preview (suggestions only here, not in PDF)
        st.subheader("Highlighted preview")

        # Color legend bar
        st.markdown(
            """
            <div style="display: flex; gap: 1rem; flex-wrap: wrap; align-items: center; padding: 0.75rem 0; margin-bottom: 0.5rem;">
                <span style="display: inline-flex; align-items: center; gap: 0.5rem;">
                    <span style="display: inline-block; width: 24px; height: 18px; background: #FFFF00; border: 1px solid #ccc; border-radius: 3px;"></span>
                    <span>missing item</span>
                </span>
                <span style="display: inline-flex; align-items: center; gap: 0.5rem;">
                    <span style="display: inline-block; width: 24px; height: 18px; background: #FF66CC; border: 1px solid #ccc; border-radius: 3px;"></span>
                    <span>mismatch item</span>
                </span>
                <span style="display: inline-flex; align-items: center; gap: 0.5rem;">
                    <span style="display: inline-block; width: 24px; height: 18px; background: #E64D4D; border: 1px solid #ccc; border-radius: 3px;"></span>
                    <span>incorrect item</span>
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Suggestions only on preview (not in the PDF)
        suggested_total = result.get("suggested_correct_total", "").strip()
        suggested_client = result.get("suggested_correct_client_name", "").strip()
        if maturity == "missing" or suggested_total or suggested_client:
            with st.container():
                if maturity == "missing":
                    st.info("**Suggestion:** The maturity date is missing.")
                if suggested_client and client == "inconsistent":
                    st.info(f"**Suggestion:** The client name should be {suggested_client}")
                if suggested_total and total == "incorrect":
                    st.info(f"**Suggestion:** The total should be {suggested_total}")

        preview_images = pdf_to_images(out_path)
        for i, img_bytes in enumerate(preview_images):
            st.image(img_bytes, caption=f"Page {i + 1}", use_container_width=True)

        with open(out_path, "rb") as f:
            pdf_bytes = f.read()
        st.download_button(
            "Download highlighted PDF",
            data=pdf_bytes,
            file_name=f"highlighted_{uploaded.name}",
            mime="application/pdf",
            use_container_width=True,
        )
