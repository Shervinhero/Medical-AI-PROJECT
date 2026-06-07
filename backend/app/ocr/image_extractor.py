from __future__ import annotations

import io
import logging
import os

from app.ocr.text_utils import normalize_ocr_text

logger = logging.getLogger("medical_ai.ocr.image")


def extract_text_from_image(image_bytes: bytes) -> tuple[str, dict]:
    """OCR a JPEG/PNG lab photo or scan."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError as e:
        logger.warning("tesseract_deps_missing: %s", e)
        return "", {"extraction_mode": "image", "ocr_used": False, "error": str(e)}

    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        lang = os.getenv("TESSERACT_LANG", "eng+deu")
        text = pytesseract.image_to_string(img, lang=lang) or ""
        text = normalize_ocr_text(text)
        return text, {
            "extraction_mode": "image_ocr",
            "ocr_used": True,
            "page_count": 1,
            "ocr_pages": [1],
            "digital_pages": [],
            "tesseract_lang": lang,
        }
    except Exception as e:
        logger.warning("image_ocr_failed: %s", e)
        return "", {"extraction_mode": "image", "ocr_used": False, "error": str(e)}
