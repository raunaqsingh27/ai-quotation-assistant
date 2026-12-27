"""Turn an uploaded PDF or Excel file into plain text for the LLM."""
from io import BytesIO
from pathlib import Path

import pdfplumber
from openpyxl import load_workbook

MAX_CHARS = 20_000  # keeps one request within free-tier limits


def _pdf(data: bytes) -> str:
    with pdfplumber.open(BytesIO(data)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _excel(data: bytes) -> str:
    book = load_workbook(BytesIO(data), read_only=True, data_only=True)
    lines = []
    for sheet in book:
        lines.append(f"Sheet: {sheet.title}")
        for row in sheet.iter_rows(values_only=True):
            if any(cell is not None for cell in row):
                lines.append(" | ".join("" if c is None else str(c) for c in row))
    return "\n".join(lines)


def check_length(text: str) -> str:
    if len(text) > MAX_CHARS:
        raise ValueError(f"Document is too long ({len(text):,} of {MAX_CHARS:,} characters).")
    return text


def read_document(name: str, data: bytes) -> str:
    reader = {".pdf": _pdf, ".xlsx": _excel}.get(Path(name).suffix.lower())
    if reader is None:
        raise ValueError("Only .pdf and .xlsx files are supported.")
    try:
        text = reader(data).strip()
    except Exception as exc:
        raise ValueError(f"Could not read {name}. Is the file damaged or locked?") from exc
    if not text:
        raise ValueError("No text found. Scanned PDFs are not supported.")
    return check_length(text)
