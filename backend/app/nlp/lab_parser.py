from __future__ import annotations

from dataclasses import dataclass

from app.nlp.marker_categories import category_for
from app.nlp.semantic_lab_mapper import MappedMarker, map_laboratory_text


@dataclass(frozen=True)
class ParsedMarker:
    marker: str
    value: float | None
    unit: str | None
    raw: str | None = None
    confidence: float = 0.85
    match_method: str = "semantic"
    category: str | None = None


def parse_lab_markers(text: str) -> list[ParsedMarker]:
    """
    Universal laboratory parser entry point.
    Delegates to semantic_lab_mapper (alias + OCR + fuzzy pipeline).
    """
    mapped: list[MappedMarker] = map_laboratory_text(text)
    return [
        ParsedMarker(
            marker=m.marker,
            value=m.value,
            unit=m.unit,
            raw=m.raw,
            confidence=m.confidence,
            match_method=m.match_method,
            category=category_for(m.marker),
        )
        for m in mapped
    ]
