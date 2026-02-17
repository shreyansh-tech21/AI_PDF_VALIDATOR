"""
Highlight PDF regions based on LLM classification errors.
Saves highlighted PDFs to highlighted_pdfs/.
"""

import os
from pathlib import Path
from typing import Optional

import fitz

OUTPUT_DIR = Path(__file__).resolve().parent / "highlighted_pdfs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# RGB 0–1: yellow, magenta, red
COLORS = {
    "maturity_date": (1.0, 1.0, 0.0),
    "client_name": (1.0, 0.4, 0.8),
    "total": (1.0, 0.3, 0.3),
}


def _highlight_text_on_page(page, text: str, color: tuple) -> None:
    """Highlight all occurrences of text on the page with the given color."""
    instances = page.search_for(text, quads=True)
    for quad in instances:
        annot = page.add_highlight_annot(quad)
        annot.set_colors(stroke=color, fill=color)
        annot.update()


def highlight_errors_in_pdf(pdf_path: str, classification: dict, output_path: Optional[str] = None) -> str:
    """
    Open the PDF, highlight regions that match the reported errors, save to file.

    classification: dict with keys maturity_date, client_name, total
                   values: "present"|"missing", "consistent"|"inconsistent", "correct"|"incorrect"

    output_path: if given, save here; otherwise save to highlighted_pdfs/<input_filename>.

    Returns path to the saved highlighted PDF.
    """
    path = Path(pdf_path)
    if not path.is_absolute():
        path = Path.cwd() / pdf_path
    doc = fitz.open(path)

    for page in doc:
        if classification.get("maturity_date") == "missing":
            _highlight_text_on_page(page, "Maturity Date", COLORS["maturity_date"])
        if classification.get("client_name") == "inconsistent":
            _highlight_text_on_page(page, "Client:", COLORS["client_name"])
        if classification.get("total") == "incorrect":
            _highlight_text_on_page(page, "Total:", COLORS["total"])

    out_path = output_path if output_path else OUTPUT_DIR / path.name
    doc.save(str(out_path))
    doc.close()
    return str(out_path)
