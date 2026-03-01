import io
import re
from typing import Dict, Any

from PyPDF2 import PdfReader


TECH_KEYWORDS = [
    "python",
    "java",
    "javascript",
    "typescript",
    "c++",
    "c#",
    "go",
    "rust",
    "react",
    "angular",
    "vue",
    "django",
    "flask",
    "spring",
    "node",
    "express",
    "postgresql",
    "mysql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "tensorflow",
    "pytorch",
    "pandas",
    "spark",
]


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    texts = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001
            continue
    return "\n".join(texts)


def extract_resume_info(uploaded_file) -> Dict[str, Any]:
    """
    Extract simple structured info from an uploaded resume (PDF or text).

    Returns a dict with possible keys:
    - full_name
    - email_address
    - phone_number
    - tech_stack
    """
    content_bytes = uploaded_file.read()
    name = getattr(uploaded_file, "name", "") or ""
    lower_name = name.lower()

    if lower_name.endswith(".pdf"):
        text = _extract_text_from_pdf(content_bytes)
    else:
        text = content_bytes.decode("utf-8", errors="ignore")

    text_lower = text.lower()

    # Email
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    email = email_match.group(0) if email_match else ""

    # Phone (very simple heuristic)
    phone_match = re.search(r"(\+?\d[\d\s\-]{7,}\d)", text)
    phone = phone_match.group(0).strip() if phone_match else ""

    # Full name (best-effort: first non-empty line that is not contact info)
    full_name = ""
    for line in text.splitlines():
        line_stripped = line.strip()
        if not line_stripped:
            continue
        if email and email in line_stripped:
            continue
        if phone and phone in line_stripped:
            continue
        # Keep it short: likely a name if <= 5 words
        if 1 <= len(line_stripped.split()) <= 5:
            full_name = line_stripped
            break

    # Tech stack by keyword scan
    found = sorted({kw for kw in TECH_KEYWORDS if kw in text_lower})
    tech_stack = ", ".join(found)

    return {
        "full_name": full_name,
        "email_address": email,
        "phone_number": phone,
        "tech_stack": tech_stack,
        "raw_text_preview": text[:1000],
    }

