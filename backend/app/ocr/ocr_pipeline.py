from __future__ import annotations

import io
import logging
import os
import re

import fitz  # PyMuPDF

from app.ocr.text_utils import normalize_ocr_text

logger = logging.getLogger("medical_ai.ocr")

# Minimum average chars per page to consider digital text sufficient
MIN_CHARS_PER_PAGE = int(os.getenv("OCR_MIN_CHARS_PER_PAGE", "80"))
OCR_DPI_SCALE = float(os.getenv("OCR_DPI_SCALE", "2.0"))


def _page_text_density(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def _ocr_page_with_tesseract(page: fitz.Page) -> str:
    """Render PDF page to image and run Tesseract OCR."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError as e:
        logger.warning("tesseract_deps_missing: %s", e)
        return ""

    try:
        mat = fitz.Matrix(OCR_DPI_SCALE, OCR_DPI_SCALE)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        lang = os.getenv("TESSERACT_LANG", "eng+deu")
        text = pytesseract.image_to_string(img, lang=lang)
        return text or ""
    except Exception as e:
        logger.warning("tesseract_page_failed: %s", e)
        return ""


def extract_text_hybrid(pdf_bytes: bytes) -> tuple[str, dict]:
    """
    Hybrid extraction:
    1. PyMuPDF text layer per page
    2. Tesseract OCR fallback for sparse/scanned pages

    Returns (text, metadata).
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_count = len(doc)
    parts: list[str] = []
    ocr_pages: list[int] = []
    digital_pages: list[int] = []

    for i, page in enumerate(doc):
        digital = page.get_text("text") or ""
        density = _page_text_density(digital)

        if density >= MIN_CHARS_PER_PAGE:
            parts.append(digital)
            digital_pages.append(i + 1)
        else:
            ocr_text = _ocr_page_with_tesseract(page)
            if _page_text_density(ocr_text) > density:
                parts.append(ocr_text)
                ocr_pages.append(i + 1)
                logger.info("ocr_fallback page=%s chars=%s", i + 1, len(ocr_text))
            else:
                parts.append(digital or ocr_text)
                if digital:
                    digital_pages.append(i + 1)
                elif ocr_text:
                    ocr_pages.append(i + 1)

    text = normalize_ocr_text("\n".join(parts))
    meta = {
        "page_count": page_count,
        "ocr_pages": ocr_pages,
        "digital_pages": digital_pages,
        "ocr_used": len(ocr_pages) > 0,
        "extraction_mode": "hybrid",
    }
    return text, meta
