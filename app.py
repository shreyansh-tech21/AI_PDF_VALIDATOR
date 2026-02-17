"""
Streamlit UI for PDF document auditing.
Upload any PDF → calls the API → preview & download highlighted PDF.
Works with any PDF; Investment Summary fields are validated when applicable.
"""

import base64
import os
import tempfile
from pathlib import Path

import fitz
import requests
import streamlit as st

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# API base URL (e.g. http://localhost:8000 when running uvicorn api:app --port 8000)
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")


def call_analyze_api(pdf_bytes: bytes, filename: str) -> dict:
    """POST PDF to /api/analyze; returns JSON with classification and highlighted_pdf_base64."""
    url = f"{API_BASE_URL}/api/analyze"
    files = {"file": (filename, pdf_bytes, "application/pdf")}
    params = {"include_highlighted_pdf": True}
    r = requests.post(url, files=files, params=params, timeout=120)
    r.raise_for_status()
    return r.json()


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

st.title("📄 PDF Document Auditor")
st.caption("Upload any PDF. Select a file to analyze—we validate Investment Summary fields (maturity date, client name, total) when applicable.")

# Clear previous results when a different file is uploaded (delete temp highlighted file)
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

    pdf_bytes = uploaded.read()

    if st.button("Analyze", type="primary", use_container_width=True):
        with st.spinner("Calling API..."):
            try:
                data = call_analyze_api(pdf_bytes, uploaded.name)
            except requests.exceptions.ConnectionError:
                st.error(
                    f"Could not reach the API at {API_BASE_URL}. "
                    "Start it with: uvicorn api:app --reload --port 8000"
                )
                st.stop()
            except requests.exceptions.HTTPError as e:
                st.error(f"API error: {e.response.status_code} — {e.response.text[:500]}")
                st.stop()
            except Exception as e:
                st.error(str(e))
                st.stop()

        result = data.get("classification") or data
        highlighted_b64 = data.get("highlighted_pdf_base64")
        highlighted_bytes = base64.b64decode(highlighted_b64) if highlighted_b64 else None

        out_path = None
        if highlighted_bytes:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(highlighted_bytes)
                out_path = tmp.name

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
        maturity = result.get("maturity_date") or ""
        client = result.get("client_name") or ""
        total = result.get("total") or ""
        is_na = maturity == "n/a" or client == "n/a" or total == "n/a"

        if is_na:
            st.info("This document was not classified as an Investment Summary. Investment Summary–specific checks are marked N/A.")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Maturity date", maturity or "—")
            if maturity == "missing":
                st.caption("⚠️ Missing")
            elif maturity == "n/a":
                st.caption("N/A")
        with col2:
            st.metric("Client name", client or "—")
            if client == "inconsistent":
                st.caption("⚠️ Mismatch")
            elif client == "n/a":
                st.caption("N/A")
        with col3:
            st.metric("Total", total or "—")
            if total == "incorrect":
                st.caption("⚠️ Wrong sum")
            elif total == "n/a":
                st.caption("N/A")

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

        # Suggestions only for Investment Summary results (not when n/a)
        suggested_total = (result.get("suggested_correct_total") or "").strip()
        suggested_client = (result.get("suggested_correct_client_name") or "").strip()
        if not is_na and (maturity == "missing" or suggested_total or suggested_client):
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
