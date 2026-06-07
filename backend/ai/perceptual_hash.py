from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger("medical_ai.radiology.perceptual_hash")

IMAGE_SUFFIXES = {".jpeg", ".jpg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def compute_phash(path: Path, hash_size: int = 16) -> str:
    """Perceptual hash (pHash) for near-duplicate detection."""
    try:
        import imagehash
        from PIL import Image
    except ImportError as e:
        raise ImportError("pip install imagehash Pillow") from e

    with Image.open(path) as img:
        return str(imagehash.phash(img.convert("RGB"), hash_size=hash_size))


def hamming_distance(h1: str, h2: str) -> int:
    import imagehash

    return imagehash.hex_to_hash(h1) - imagehash.hex_to_hash(h2)


def is_duplicate(phash: str, index: dict[str, str], threshold: int = 0) -> bool:
    """Exact phash match by default; threshold>0 allows near-duplicates."""
    if phash in index:
        return True
    if threshold <= 0:
        return False
    try:
        import imagehash

        h = imagehash.hex_to_hash(phash)
        for existing in index:
            if h - imagehash.hex_to_hash(existing) <= threshold:
                return True
    except Exception:
        pass
    return False
