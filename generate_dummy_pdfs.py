"""
Generate dummy Investment Summary PDFs for validation testing.
Three document types:
  1. Missing maturity date
  2. Client name mismatch (header vs body)
  3. Wrong total (line items sum != stated total)
"""

import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)
from reportlab.lib.enums import TA_CENTER, TA_RIGHT


# Output directory for generated PDFs
OUTPUT_DIR = "dummy_pdfs"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def _base_investment_data():
    """Shared investment line items (amounts sum to 125,000)."""
    return [
        ["Bond Fund A", "50,000.00"],
        ["Equity Fund B", "35,000.00"],
        ["Money Market C", "25,000.00"],
        ["Fixed Income D", "15,000.00"],
    ]


def _build_doc(filename, title="Investment Summary"):
    """Create a SimpleDocTemplate for the given filename."""
    path = os.path.join(OUTPUT_DIR, filename)
    doc = SimpleDocTemplate(
        path,
        pagesize=A4,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72,
    )
    return doc, path


def _style_table(data, col_widths=None):
    if col_widths is None:
        col_widths = [3 * inch, 1.5 * inch]
    t = Table(data, colWidths=col_widths)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4472C4")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 11),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 1), (-1, -1), 10),
                ("TOPPADDING", (0, 1), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ]
        )
    )
    return t


def generate_missing_maturity_date():
    """
    Type 1: Investment summary with missing maturity date.
    All other fields present; maturity date is blank or omitted.
    """
    doc, path = _build_doc("01_investment_summary_missing_maturity.pdf")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Investment Summary", styles["Title"]))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Client: Acme Corporation", styles["Normal"]))
    story.append(Paragraph("Report Date: " + datetime.now().strftime("%Y-%m-%d"), styles["Normal"]))
    story.append(Paragraph("Maturity Date: ", styles["Normal"]))  # Intentionally blank
    story.append(Spacer(1, 0.25 * inch))

    rows = [["Investment", "Amount (USD)"]] + _base_investment_data()
    story.append(_style_table(rows))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("Total: 125,000.00", styles["Normal"]))
    story.append(Spacer(1, 0.3 * inch))
    

    doc.build(story)
    return path


def generate_client_name_mismatch():
    """
    Type 2: Client name mismatch.
    Header says one client; body/footer says another.
    """
    doc, path = _build_doc("02_investment_summary_client_name_mismatch.pdf")
    styles = getSampleStyleSheet()
    story = []

    # Header text: wrong client name
    story.append(Paragraph("Investment Summary — Client: Beta Holdings Ltd", styles["Title"]))
    story.append(Spacer(1, 0.2 * inch))
    # Body: different client name (mismatch)
    story.append(Paragraph("Client: Acme Corporation", styles["Normal"]))
    story.append(Paragraph("Report Date: " + datetime.now().strftime("%Y-%m-%d"), styles["Normal"]))
    story.append(Paragraph("Maturity Date: 2026-12-31", styles["Normal"]))
    story.append(Spacer(1, 0.25 * inch))

    rows = [["Investment", "Amount (USD)"]] + _base_investment_data()
    story.append(_style_table(rows))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("Total: 125,000.00", styles["Normal"]))
    story.append(Spacer(1, 0.3 * inch))
    

    doc.build(story)
    return path


def generate_wrong_total():
    """
    Type 3: Wrong total.
    Line items sum to 125,000 but stated total is different (e.g. 130,000).
    """
    doc, path = _build_doc("03_investment_summary_wrong_total.pdf")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Investment Summary", styles["Title"]))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Client: Acme Corporation", styles["Normal"]))
    story.append(Paragraph("Report Date: " + datetime.now().strftime("%Y-%m-%d"), styles["Normal"]))
    story.append(Paragraph("Maturity Date: 2026-12-31", styles["Normal"]))
    story.append(Spacer(1, 0.25 * inch))

    rows = [["Investment", "Amount (USD)"]] + _base_investment_data()
    story.append(_style_table(rows))
    story.append(Spacer(1, 0.15 * inch))
    # Wrong total: actual sum is 125,000
    story.append(Paragraph("Total: 130,000.00", styles["Normal"]))
    story.append(Spacer(1, 0.3 * inch))
    

    doc.build(story)
    return path


def generate_all():
    """Generate one PDF of each type and return their paths."""
    paths = []
    paths.append(generate_missing_maturity_date())
    paths.append(generate_client_name_mismatch())
    paths.append(generate_wrong_total())
    return paths


if __name__ == "__main__":
    print("Generating dummy Investment Summary PDFs...")
    for p in generate_all():
        print("  Created:", p)
    print("Done. Output directory:", os.path.abspath(OUTPUT_DIR))
