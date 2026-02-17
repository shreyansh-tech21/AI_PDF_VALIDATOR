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
    system_message = """You are a document auditor. You accept ANY document; only apply Investment Summary rules when the document is clearly an Investment Summary (e.g. has "Investment Summary", maturity date, client, investment table with Total).

- If the document IS an Investment Summary, apply these rules:
  1. Maturity date: If "Maturity Date:" is empty or missing, answer "missing". Otherwise "present".
  2. Client name: If different client names appear in different places (e.g. header vs body), answer "inconsistent". Otherwise "consistent".
  3. Total: Sum the amounts in the investment table (ignore commas). If the stated "Total:" equals that sum, answer "correct". Otherwise "incorrect".
  When client_name is "inconsistent", add "suggested_correct_client_name". When total is "incorrect", add "suggested_correct_total" (correct sum, e.g. "125,000.00").

- If the document is NOT an Investment Summary (e.g. invoice, letter, form, other PDF), set maturity_date, client_name, and total to "n/a". Do not add suggested_correct_client_name or suggested_correct_total.

You must respond with ONLY a single line of valid JSON. Keys: maturity_date, client_name, total; optionally suggested_correct_client_name, suggested_correct_total.
Examples:
  Investment Summary: {"maturity_date": "present", "client_name": "inconsistent", "total": "incorrect", "suggested_correct_client_name": "Acme Corp", "suggested_correct_total": "125,000.00"}
  Other document: {"maturity_date": "n/a", "client_name": "n/a", "total": "n/a"}"""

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
    