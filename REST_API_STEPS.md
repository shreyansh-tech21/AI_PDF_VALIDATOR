# Step-by-Step: Turning Your Project Into a REST API

This guide walks you through how the REST API works so you can understand it well. We go step by step.

---

## Step 1: What Is a REST API in This Project?

- **Current setup:** You have a **Streamlit app** (`app.py`). A user opens a webpage, uploads a PDF, clicks "Analyze," and sees results in the browser.
- **REST API:** The **same logic** (extract text → classify with LLM → highlight PDF) is exposed over **HTTP**. Any client (another app, a script, Postman, curl) can send a **request** (e.g. POST with a PDF) and get a **response** (JSON with classification + optional highlighted PDF).

So: same backend, two ways to use it — **UI (Streamlit)** or **API (HTTP)**.

---

## Step 2: What the API Does (Same as Your Streamlit Flow)

The API does exactly what the Streamlit app does:

| Step | What happens |
|------|----------------|
| 1 | Accept an uploaded PDF file |
| 2 | Extract text from the PDF (`extract_text`) |
| 3 | Send text to the LLM and get classification (`classify_investment_summary`) |
| 4 | Highlight errors in the PDF (`highlight_errors_in_pdf`) |
| 5 | Return JSON: classification + (optionally) the highlighted PDF as base64 |

No new business logic — we just wrap the existing functions in HTTP endpoints.

---

## Step 3: Tools We Use

- **FastAPI** – Library to define routes (URLs), request/response shapes, and validation. It also generates interactive docs at `/docs`.
- **Uvicorn** – Server that runs the FastAPI app and handles HTTP requests.

Your `requirements.txt` already includes:

```text
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
```

---

## Step 4: The Endpoints (What the API Exposes)

The API is defined in **`api.py`**. It has three endpoints:

| Method | URL | Purpose |
|--------|-----|--------|
| `GET` | `/` | Simple info + link to docs |
| `GET` | `/health` | Health check (e.g. for monitoring) |
| `POST` | `/api/analyze` | **Main one:** upload a PDF, get classification + optional highlighted PDF |

For **`POST /api/analyze`**:

- **Request:** `multipart/form-data` with a field named **`file`** (the PDF). Optional query parameter **`include_highlighted_pdf`** (default `true`) to include the highlighted PDF in the response.
- **Response:** JSON like:
  - `classification`: `maturity_date`, `client_name`, `total`, and when relevant `suggested_correct_client_name`, `suggested_correct_total`
  - `highlighted_pdf_base64`: base64 string of the highlighted PDF (if requested).

---

## Step 5: Install and Run the Server

Do this in your project folder (where `requirements.txt` and `api.py` are).

**5.1 – Install dependencies (if not already):**

```bash
pip install -r requirements.txt
```

**5.2 – Ensure `.env` has your Groq key (same as for Streamlit):**

```text
GROQ_API_KEY=your_key_here
```

**5.3 – Start the API server:**

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

- `api:app` = module `api`, variable `app` (the FastAPI app).
- `--reload` = restart server when you change code (handy for development).
- `--host 0.0.0.0` = listen on all interfaces (so you can call it from another machine if needed).
- `--port 8000` = use port 8000.

You should see something like: `Uvicorn running on http://0.0.0.0:8000`.

---

## Step 6: Call the API (Three Ways)

### 6.1 – Browser (interactive docs)

1. Open: **http://localhost:8000/docs**
2. Find **POST /api/analyze**, click **Try it out**.
3. Click **Choose File**, select a PDF, leave **include_highlighted_pdf** as `true` (or uncheck to get only classification).
4. Click **Execute**. You’ll see the JSON response (and the base64 PDF if you asked for it).

### 6.2 – Command line (curl)

```bash
curl -X POST "http://localhost:8000/api/analyze?include_highlighted_pdf=true" -F "file=@dummy_pdfs/01_investment_summary_missing_maturity.pdf"
```

Replace the path with your PDF path. The response is JSON.

### 6.3 – Python (requests)

```python
import requests

url = "http://localhost:8000/api/analyze"
with open("dummy_pdfs/01_investment_summary_missing_maturity.pdf", "rb") as f:
    files = {"file": ("document.pdf", f, "application/pdf")}
    params = {"include_highlighted_pdf": True}
    r = requests.post(url, files=files, params=params)

data = r.json()
print("Classification:", data["classification"])
# Optional: decode and save highlighted PDF
if data.get("highlighted_pdf_base64"):
    import base64
    pdf_bytes = base64.b64decode(data["highlighted_pdf_base64"])
    with open("output_highlighted.pdf", "wb") as out:
        out.write(pdf_bytes)
```

---

## Step 7: How the Code Flows (Request → Response)

When someone calls **POST /api/analyze** with a PDF, this is what happens inside **`api.py`**:

1. **Validate:** Check that the upload is a PDF and under the size limit (e.g. 20 MB). If not → return 400.
2. **Save to temp file:** Write the uploaded bytes to a temporary file (so existing functions that take a path still work).
3. **Reuse your logic:**
   - `extract_text(tmp_path)` → full text
   - `classify_investment_summary(text)` → dict with maturity_date, client_name, total, etc.
   - `highlight_errors_in_pdf(tmp_path, classification_dict)` → path to highlighted PDF
4. **Build response:** Put the classification into a Pydantic model and, if requested, read the highlighted PDF and encode it as base64.
5. **Cleanup:** Delete the temp file.
6. **Return:** JSON with `classification` and (optionally) `highlighted_pdf_base64`. On error → return 500 with detail.

So: **one HTTP request** triggers the same pipeline as your Streamlit "Analyze" button; the only difference is the response is JSON (and base64 PDF) instead of HTML.

---

## Quick Reference

| I want to… | Do this |
|------------|--------|
| Run the API | `uvicorn api:app --reload --host 0.0.0.0 --port 8000` |
| Open docs | http://localhost:8000/docs |
| Check health | GET http://localhost:8000/health |
| Analyze a PDF | POST http://localhost:8000/api/analyze with form field `file` |
| Get only classification (no PDF) | Same POST with `include_highlighted_pdf=false` |

If you want to go deeper next, we can walk through **one function in `api.py` line by line** (e.g. `analyze_pdf`) or add more endpoints (e.g. health with DB checks, or a separate download URL for the highlighted PDF).
