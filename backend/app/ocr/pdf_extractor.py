from __future__ import annotations

from app.ocr.ocr_pipeline import extract_text_hybrid
from app.ocr.text_utils import normalize_ocr_text


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text using hybrid digital + Tesseract OCR pipeline."""
    text, _meta = extract_text_hybrid(pdf_bytes)
    return text


def extract_text_from_pdf_with_meta(pdf_bytes: bytes) -> tuple[str, dict]:
    return extract_text_hybrid(pdf_bytes)
