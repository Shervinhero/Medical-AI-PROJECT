from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from app.nlp.fuzzy_matcher import extract_marker_from_line, fuzzy_resolve_marker
from app.nlp.marker_aliases import alias_count, resolve_canonical
from app.nlp.medical_ranges import get_reference
from app.nlp.german_lab_parser import (
    is_german_header_line,
    is_panel_header,
    preprocess_german_lab_text,
    strip_german_table_noise,
)
from app.nlp.ocr_correction_engine import correct_ocr_text, reconstruct_lines
from app.nlp.unit_normalizer import extract_unit_from_line, normalize_unit, normalize_value

logger = logging.getLogger("medical_ai.nlp.mapper")


@dataclass
class MappedMarker:
    marker: str
    value: float | None
    unit: str | None
    raw: str | None
    confidence: float
    match_method: str  # exact | fuzzy | regex
    category: str | None = None


def _num(s: str) -> float | None:
    s = s.strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _extract_value(line: str) -> tuple[float | None, str | None]:
    """Extract numeric value and optional H/L flag from line."""
    l = line.strip()
    flag = None
    if re.search(r"\bH\b|\bHIGH\b|↑|▲", l, re.I):
        flag = "H"
    elif re.search(r"\bL\b|\bLOW\b|↓|▼", l, re.I):
        flag = "L"

    m = re.search(r"([<>]=?)\s*([0-9]+(?:[.,][0-9]+)?)", l)
    if m:
        return _num(m.group(2)), flag

    # Prefer last number on line (often result vs reference)
    nums = re.findall(r"(?<![\w/])([0-9]+(?:[.,][0-9]+)?)(?![\w/])", l)
    if nums:
        return _num(nums[-1]), flag

    return None, flag


def _line_has_qualitative(line: str) -> str | None:
    l = line.lower()
    if re.search(
        r"\b(positive|positiv|reactive|reaktiv|detected|nachweis|detectiert)\b", l
    ):
        return "Positive"
    if re.search(
        r"\b(negative|negativ|non.?reactive|nicht\s+reaktiv|not detected|"
        r"nicht nachgewiesen|nicht detektiert)\b",
        l,
    ):
        return "Negative"
    return None


def _extract_value_german_aware(line: str) -> tuple[float | None, str | None]:
    """Prefer result values on German multi-column lab rows."""
    cleaned = strip_german_table_noise(line)
    if cleaned:
        val, flag = _extract_value(cleaned)
        if val is not None:
            return val, flag
    return _extract_value(line)


def map_laboratory_text(text: str) -> list[MappedMarker]:
    """
    Universal laboratory mapping pipeline:
    OCR correction → line reconstruction → alias/fuzzy resolution → value extraction.
    """
    corrected = correct_ocr_text(text)
    corrected = preprocess_german_lab_text(corrected)
    lines = reconstruct_lines(corrected)

    logger.info(
        "mapper_start lines=%s alias_index_size=%s",
        len(lines),
        alias_count(),
    )

    found: dict[str, MappedMarker] = {}

    for ln in lines:
        # Skip obvious headers
        if re.match(
            r"^(test|result|reference|unit|normal|patient|date)\b", ln, re.I
        ) or is_german_header_line(ln):
            continue

        canonical, conf, fragment = extract_marker_from_line(ln)
        method = "fuzzy" if conf < 0.96 else "exact"

        if not canonical:
            # Try inline "Marker: value" with loose alias tokens
            for token in re.split(r"[\s:,\-]+", ln):
                if len(token) < 2:
                    continue
                c = resolve_canonical(token)
                if c:
                    canonical, conf, fragment, method = c, 0.9, token, "exact"
                    break

        if not canonical:
            continue

        ref = get_reference(canonical)
        if not ref or is_panel_header(canonical):
            continue

        value, flag = _extract_value_german_aware(ln)
        qual = _line_has_qualitative(ln)

        unit = extract_unit_from_line(ln) or ref.unit
        unit = normalize_unit(unit)

        if value is not None and unit and ref.unit:
            value = normalize_value(canonical, value, unit, ref.unit)
            unit = ref.unit

        # Qualitative-only markers
        if value is None and qual:
            value = 1.0 if qual == "Positive" else 0.0

        if value is None and flag is None and qual is None:
            continue

        entry = MappedMarker(
            marker=canonical,
            value=value,
            unit=unit or ref.unit,
            raw=ln,
            confidence=conf,
            match_method=method,
        )

        # Keep highest confidence per marker
        prev = found.get(canonical)
        if not prev or entry.confidence > prev.confidence:
            found[canonical] = entry

    results = list(found.values())
    logger.info(
        "mapper_done markers=%s sample=%s",
        len(results),
        [(m.marker, m.confidence) for m in results[:8]],
    )
    return results
