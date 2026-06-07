from __future__ import annotations

import re

from app.nlp.german_aliases import GERMAN_LAB_CODES
from app.nlp.marker_aliases import resolve_canonical

# Section headers without numeric results
_PANEL_MARKERS = frozenset({"Lipid Profile", "CBC Panel"})

_HEADER_RE = re.compile(
    r"^(laborwerte|laborident|einheit|normalwert|patient|geb\.?|name|"
    r"seite|datum|fortsetzung|befund|arzt|labor|krankenhaus|moeini)\b",
    re.I,
)

_DATE_RE = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")
_RANGE_RE = re.compile(
    r"\b\d+[.,]?\d*\s*[-–]\s*\d+[.,]?\d*\b|\b<\s*\d+[.,]?\d*\b|\b>\s*\d+[.,]?\d*\b"
)
_PLACEHOLDER_RE = re.compile(r"\b(kA|k\.A\.|n\.?A\.?|\*+)\b", re.I)


def is_panel_header(canonical: str | None) -> bool:
    return canonical in _PANEL_MARKERS


def preprocess_german_lab_text(text: str) -> str:
    """Normalize German lab PDF/OCR text and expand Laborident codes."""
    t = text.replace("\u00a0", " ")
    lines_out: list[str] = []
    for raw in t.splitlines():
        ln = raw.strip()
        if not ln:
            continue
        m = re.match(r"^([A-Z][A-Z0-9]{2,12})\s+(.+)$", ln)
        if m:
            code, rest = m.group(1), m.group(2)
            canonical = GERMAN_LAB_CODES.get(code.upper())
            if canonical:
                ln = f"{canonical} {rest}"
            else:
                resolved = resolve_canonical(code)
                if resolved:
                    ln = f"{resolved} {rest}"
        lines_out.append(ln)
    return "\n".join(lines_out)


def strip_german_table_noise(line: str) -> str:
    """Remove reference ranges, dates, and placeholders before value extraction."""
    s = line
    s = _DATE_RE.sub(" ", s)
    s = _RANGE_RE.sub(" ", s)
    s = _PLACEHOLDER_RE.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_german_header_line(line: str) -> bool:
    return bool(_HEADER_RE.search(line.strip()))
