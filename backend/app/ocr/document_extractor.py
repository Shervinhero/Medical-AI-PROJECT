from __future__ import annotations

from app.ocr.image_extractor import extract_text_from_image
from app.ocr.pdf_extractor import extract_text_from_pdf_with_meta

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}


def extract_document_text(filename: str, data: bytes) -> tuple[str, dict]:
    """Extract text from PDF or image (German + English OCR)."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf_with_meta(data)
    for ext in _IMAGE_SUFFIXES:
        if lower.endswith(ext):
            return extract_text_from_image(data)
    raise ValueError(f"Unsupported file type: {filename}")
