# AiPdfValidation – Dummy PDF Generator

Generate dummy **Investment Summary** PDFs for validation/testing. Documents are classified into three types:

| Type | Description |
|------|-------------|
| **1. Missing maturity date** | Investment summary with report date and client, but maturity date left blank. |
| **2. Client name mismatch** | Header shows one client (e.g. "Beta Holdings Ltd"), body shows another (e.g. "Acme Corporation"). |
| **3. Wrong total** | Line items sum to 125,000.00 but the stated total is 130,000.00. |

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Generate all three PDFs:

```bash
python generate_dummy_pdfs.py
```

Output is written to the `dummy_pdfs/` folder:

- `01_investment_summary_missing_maturity.pdf`
- `02_investment_summary_client_name_mismatch.pdf`
- `03_investment_summary_wrong_total.pdf`

## Programmatic use

```python
from generate_dummy_pdfs import (
    generate_missing_maturity_date,
    generate_client_name_mismatch,
    generate_wrong_total,
    generate_all,
)

# Generate one type
generate_missing_maturity_date()

# Generate all three; returns list of file paths
paths = generate_all()
```

## Run the UI (Streamlit)

```bash
streamlit run app.py
```

Then open the URL in your browser (e.g. http://localhost:8501). Upload an Investment Summary PDF, click **Analyze**, then download the highlighted PDF.

## Run the API (FastAPI)

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

- **Docs:** http://localhost:8000/docs  
- **Health:** `GET /health`  
- **Analyze PDF:** `POST /api/analyze` with form field `file` (PDF). Optional query param `include_highlighted_pdf=true` (default) to get the highlighted PDF as base64 in the JSON response.

Example with curl:

```bash
curl -X POST "http://localhost:8000/api/analyze?include_highlighted_pdf=true" \
  -F "file=@dummy_pdfs/01_investment_summary_missing_maturity.pdf"
```

## Dependencies

- Python 3.8+
- [ReportLab](https://www.reportlab.com/) (`reportlab>=4.0.0`)
- [Streamlit](https://streamlit.io/) for the web UI
- [FastAPI](https://fastapi.tiangolo.com/) and [Uvicorn](https://www.uvicorn.org/) for the REST API
- [PyMuPDF](https://pymupdf.readthedocs.io/) (fitz) for PDF text extraction and highlighting
- [Groq](https://console.groq.com/) for the LLM (set `GROQ_API_KEY` in `.env`)
