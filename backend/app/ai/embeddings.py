from __future__ import annotations

import logging
import os
from functools import lru_cache

import numpy as np

logger = logging.getLogger("medical_ai.embeddings")

_EMBED_DIM = 384  # all-MiniLM-L6-v2
_backend_logged = False


@lru_cache(maxsize=1)
def _load_model():
    """Lazy-load sentence-transformers model."""
    global _backend_logged
    backend = os.getenv("EMBEDDING_BACKEND", "auto").lower()

    if backend == "hash":
        if not _backend_logged:
            logger.info("embeddings_using_hash_backend (EMBEDDING_BACKEND=hash)")
            _backend_logged = True
        return None

    try:
        from sentence_transformers import SentenceTransformer

        model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        if not _backend_logged:
            logger.info("loading_embedding_model name=%s", model_name)
            _backend_logged = True
        return SentenceTransformer(model_name)
    except ImportError:
        if not _backend_logged:
            logger.info(
                "embeddings_using_hash_backend: install sentence-transformers for "
                "semantic RAG (pip install sentence-transformers)"
            )
            _backend_logged = True
        return None
    except Exception as e:
        if not _backend_logged:
            logger.info(
                "embeddings_using_hash_backend (model load failed: %s). "
                "RAG still works; for semantic search run: pip install sentence-transformers "
                "and ensure network access to download %s",
                e,
                os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
            )
            _backend_logged = True
        return None


def embed_text(text: str) -> list[float]:
    model = _load_model()
    if model is None:
        return _hash_embedding(text)
    vec = model.encode(text, normalize_embeddings=True)
    return vec.tolist()


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = _load_model()
    if model is None:
        return [_hash_embedding(t) for t in texts]
    vecs = model.encode(texts, normalize_embeddings=True)
    return [v.tolist() for v in vecs]


def _hash_embedding(text: str, dim: int = _EMBED_DIM) -> list[float]:
    """Deterministic fallback when transformers unavailable."""
    rng = np.random.default_rng(abs(hash(text)) % (2**32))
    v = rng.standard_normal(dim)
    v = v / (np.linalg.norm(v) + 1e-9)
    return v.tolist()


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb)) + 1e-9
    return float(np.dot(va, vb) / denom)
