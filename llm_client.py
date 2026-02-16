import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
from extract_text import extract_text
from highlight_pdf import highlight_errors_in_pdf

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_KEY"))

# Use a Groq model ID, e.g. "llama-3.3-70b-versatile" or "llama-3.1-8b-instant"
MODEL = "openai/gpt-oss-120b"


def chat(user_message: str, system_message: str, stream: bool = False):
    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]
    kwargs = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": 1024,
    }
    if stream:
        kwargs["stream"] = True
    completion = client.chat.completions.create(**kwargs)
    return completion


def classify_investment_summary(text: str) -> dict:
    system_message = """You are a document auditor for Investment Summary PDFs.

Rules:
1. Maturity date: If the text has "Maturity Date:" with nothing after it, or no maturity date mentioned, answer "missing". Otherwise "present".
2. Client name: If the document shows different client names in different places (e.g. header vs body), answer "inconsistent". Otherwise "consistent".
3. Total: Sum the amounts in the investment table (ignore commas). If the stated "Total:" equals that sum, answer "correct". Otherwise "incorrect".

When client_name is "inconsistent", add a key "suggested_correct_client_name" with the client name that is most likely correct (usually the one in the main body, not the header).
When total is "incorrect", add a key "suggested_correct_total" with the correct total (sum of the investment amounts, formatted with commas e.g. "125,000.00").

You must respond with ONLY a single line of valid JSON, no other text. Include only these keys: maturity_date, client_name, total, and optionally suggested_correct_client_name, suggested_correct_total.
Example: {"maturity_date": "present", "client_name": "inconsistent", "total": "incorrect", "suggested_correct_client_name": "Acme Corporation", "suggested_correct_total": "125,000.00"}"""

    response = chat(text, system_message, stream=False)
    full_content = response.choices[0].message.content.strip()

    # Extract JSON from response (in case model adds extra text)
    json_match = re.search(r"\{[^{}]*\}", full_content)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError:
            pass
    return {"raw": full_content}


if __name__ == "__main__":
    pdf_path = "dummy_pdfs/02_investment_summary_client_name_mismatch.pdf"
    text = extract_text(pdf_path)
    result = classify_investment_summary(text)
    print(json.dumps(result, indent=2))

    # Highlight errors in PDF and save to highlighted_pdfs/
    out_path = highlight_errors_in_pdf(pdf_path, result)
    print("Highlighted PDF saved:", out_path)
    