import fitz 


def extract_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    parts = [page.get_text() for page in doc]
    doc.close()
    return "\n".join(parts)

