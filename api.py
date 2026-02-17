"""
REST API for Investment Summary PDF validation.
Upload a PDF → get classification JSON and optional highlighted PDF (base64).
"""

import base64
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from extract_text import extract_text
from llm_client import classify_investment_summary
from highlight_pdf import highlight_errors_in_pdf

app = FastAPI(
    title="PDF Document Auditor API",
    description="Upload any PDF. Returns classification (maturity date, client name, total) when it's an Investment Summary; otherwise n/a. Optional highlighted PDF.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Max upload size (e.g. 20 MB)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class ClassificationResult(BaseModel):
    maturity_date: Optional[str] = None
    client_name: Optional[str] = None
    total: Optional[str] = None
    suggested_correct_client_name: Optional[str] = None
    suggested_correct_total: Optional[str] = None


class AnalyzeResponse(BaseModel):
    classification: ClassificationResult
    highlighted_pdf_base64: Optional[str] = None


@app.get("/")
def root():
    """Root: confirms the API is running and points to docs and main endpoint."""
    return {
        "service": "Investment Summary PDF Auditor API",
        "status": "running",
        "docs": "http://localhost:8000/docs",
        "health": "http://localhost:8000/health",
        "analyze": "POST http://localhost:8000/api/analyze (upload a PDF)",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_pdf(
    file: UploadFile = File(..., description="Investment Summary PDF"),
    include_highlighted_pdf: bool = True,
):
    """
    Upload a PDF. Returns classification (maturity date, client name, total)
    and optionally the highlighted PDF as base64.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {MAX_UPLOAD_BYTES // (1024*1024)} MB",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_in:
        tmp_in.write(content)
        tmp_path = tmp_in.name

    out_path = None
    try:
        text = extract_text(tmp_path)
        classification_dict = classify_investment_summary(text)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_out:
            out_path = tmp_out.name
        highlight_errors_in_pdf(tmp_path, classification_dict, output_path=out_path)

        classification = ClassificationResult(
            maturity_date=classification_dict.get("maturity_date"),
            client_name=classification_dict.get("client_name"),
            total=classification_dict.get("total"),
            suggested_correct_client_name=classification_dict.get("suggested_correct_client_name"),
            suggested_correct_total=classification_dict.get("suggested_correct_total"),
        )

        highlighted_b64 = None
        if include_highlighted_pdf and out_path and Path(out_path).exists():
            with open(out_path, "rb") as f:
                highlighted_b64 = base64.b64encode(f.read()).decode("utf-8")

        return AnalyzeResponse(classification=classification, highlighted_pdf_base64=highlighted_b64)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)
        if out_path:
            Path(out_path).unlink(missing_ok=True)
