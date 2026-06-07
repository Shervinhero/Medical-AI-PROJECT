from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from functools import lru_cache

logger = logging.getLogger("medical_ai.ner")

ENABLE_ML_NER = os.getenv("ENABLE_ML_NER", "false").lower() in {"1", "true", "yes"}


@dataclass
class NEREntity:
    text: str
    label: str
    score: float


@lru_cache(maxsize=1)
def _load_ner_pipeline():
    if not ENABLE_ML_NER:
        return None
    try:
        from transformers import pipeline

        model = os.getenv("NER_MODEL", "d4data/biomedical-ner-all")
        logger.info("loading_ner_model name=%s", model)
        return pipeline(
            "token-classification",
            model=model,
            aggregation_strategy="simple",
            device=-1,
        )
    except Exception as e:
        logger.warning("ner_model_unavailable: %s", e)
        return None


def extract_entities(text: str) -> list[NEREntity]:
    """Optional transformer NER — supplements regex pipeline."""
    pipe = _load_ner_pipeline()
    if pipe is None:
        return _regex_ner_fallback(text)

    try:
        # Limit text length for performance
        sample = text[:8000]
        raw = pipe(sample)
        return [
            NEREntity(
                text=e.get("word", ""),
                label=e.get("entity_group", "MISC"),
                score=float(e.get("score", 0.5)),
            )
            for e in raw
            if e.get("score", 0) > 0.5
        ]
    except Exception as e:
        logger.warning("ner_inference_failed: %s", e)
        return _regex_ner_fallback(text)


def _regex_ner_fallback(text: str) -> list[NEREntity]:
    """Lightweight pattern-based entity hints when ML NER disabled."""
    entities: list[NEREntity] = []
    patterns = [
        (r"\b(?:glucose|HbA1c|cholesterol|creatinine|hemoglobin)\b", "LAB_TEST"),
        (r"\b(?:mg/dL|mmol/L|IU/L|ng/mL)\b", "UNIT"),
    ]
    for pat, label in patterns:
        for m in re.finditer(pat, text, re.I):
            entities.append(NEREntity(text=m.group(0), label=label, score=0.7))
    return entities[:50]


def merge_ner_with_findings(findings: list[dict], entities: list[NEREntity]) -> list[dict]:
    """Boost confidence when NER corroborates a finding marker name in text."""
    if not entities:
        return findings
    entity_text = " ".join(e.text.lower() for e in entities)
    for f in findings:
        marker = f.get("marker", "").lower()
        if marker and marker in entity_text:
            f["confidence"] = min(0.99, float(f.get("confidence", 0.8)) + 0.05)
            f["ner_corroborated"] = True
    return findings
