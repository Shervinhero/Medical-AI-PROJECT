from __future__ import annotations

import csv
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from ai.config import DATASET_ROOT

logger = logging.getLogger("medical_ai.radiology.shenzhen")

SHENZHEN_ROOT = DATASET_ROOT / "shenzhen_tb" / "archive"
SHENZHEN_CSV = SHENZHEN_ROOT / "shenzhen_metadata.csv"

# PTB = pulmonary tuberculosis; STB = secondary TB; TB explicit
_TB_PATTERN = re.compile(
    r"\b(ptb|stb|tb\b|tubercul|pneumothorax.*ptb|hematogenous)",
    re.I,
)


@dataclass
class ShenzhenRecord:
    path: Path
    label: str  # NORMAL | TUBERCULOSIS
    findings: str
    study_id: str


def classify_findings(findings: str) -> str:
    f = findings.strip().lower()
    if f == "normal" or f.startswith("normal"):
        return "NORMAL"
    if "pneumonia" in f and not _TB_PATTERN.search(f) and "ptb" not in f:
        return "PNEUMONIA"
    if _TB_PATTERN.search(f) or "ptb" in f or "stb" in f:
        return "TUBERCULOSIS"
    return "TUBERCULOSIS"


def resolve_image_path(study_id: str) -> Path | None:
    """Images live under archive/images/images/{study_id}."""
    candidates = [
        SHENZHEN_ROOT / "images" / "images" / study_id,
        SHENZHEN_ROOT / "images" / study_id,
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def load_shenzhen_records() -> list[ShenzhenRecord]:
    if not SHENZHEN_CSV.is_file():
        raise FileNotFoundError(f"Missing Shenzhen metadata: {SHENZHEN_CSV}")

    records: list[ShenzhenRecord] = []
    skipped = 0
    with SHENZHEN_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            study_id = row["study_id"].strip()
            findings = row.get("findings", "").strip()
            path = resolve_image_path(study_id)
            if not path:
                skipped += 1
                continue
            label = classify_findings(findings)
            records.append(
                ShenzhenRecord(
                    path=path,
                    label=label,
                    findings=findings,
                    study_id=study_id,
                )
            )

    logger.info(
        "shenzhen_loaded total=%s normal=%s tb=%s skipped_missing=%s",
        len(records),
        sum(1 for r in records if r.label == "NORMAL"),
        sum(1 for r in records if r.label == "TUBERCULOSIS"),
        skipped,
    )
    return records
