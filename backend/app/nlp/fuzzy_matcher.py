from __future__ import annotations

import re
from difflib import SequenceMatcher

from app.nlp.marker_aliases import build_alias_index, resolve_canonical


def _tokenize_line(line: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9%().\-/+]+", line)


def fuzzy_ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def fuzzy_resolve_marker(fragment: str, threshold: float = 0.82) -> tuple[str | None, float]:
    """
    Resolve a text fragment to canonical marker via exact alias index then fuzzy match.
    Returns (canonical, confidence).
    """
    exact = resolve_canonical(fragment)
    if exact:
        return exact, 0.96

    norm = re.sub(r"\s+", " ", fragment.lower().strip())
    if len(norm) < 2:
        return None, 0.0

    index = build_alias_index()
    best_canonical: str | None = None
    best_score = 0.0

    for alias_key, canonical in index.items():
        if len(alias_key) < 2:
            continue
        score = fuzzy_ratio(norm, alias_key)
        # Boost if one contains the other
        if alias_key in norm or norm in alias_key:
            score = max(score, 0.88)
        if score > best_score:
            best_score = score
            best_canonical = canonical

    if best_score >= threshold and best_canonical:
        confidence = min(0.94, 0.65 + best_score * 0.35)
        return best_canonical, confidence

    return None, 0.0


def _match_longest_prefix(line: str) -> tuple[str | None, float, str]:
    """Prefer longest alias at line start (e.g. Neutrophils Abs before Neutrophils)."""
    norm = re.sub(r"\s+", " ", line.lower().strip())
    index = build_alias_index()
    best_canonical: str | None = None
    best_key = ""
    for alias_key, canonical in index.items():
        if len(alias_key) < 2:
            continue
        if norm.startswith(alias_key) and len(alias_key) > len(best_key):
            best_key = alias_key
            best_canonical = canonical
    if best_canonical:
        return best_canonical, 0.98, best_key
    return None, 0.0, ""


def extract_marker_from_line(line: str) -> tuple[str | None, float, str]:
    """
    Try multiple windows on a line to find marker name.
    Returns (canonical, confidence, matched_fragment).
    """
    prefix_hit = _match_longest_prefix(line)
    if prefix_hit[0]:
        return prefix_hit

    # Strip value portion for marker detection
    label_part = re.split(r"[:=\t]|(?:\s{2,})", line)[0]
    label_part = re.sub(r"[\d.,<>]+.*$", "", label_part).strip()
    if not label_part:
        label_part = line[:60]

    canonical, conf = fuzzy_resolve_marker(label_part)
    if canonical:
        return canonical, conf, label_part

    # Sliding token windows (1-5 tokens)
    tokens = _tokenize_line(line)
    for width in range(min(5, len(tokens)), 0, -1):
        for i in range(len(tokens) - width + 1):
            window = " ".join(tokens[i : i + width])
            if len(window) < 2:
                continue
            c, cf = fuzzy_resolve_marker(window)
            if c:
                return c, cf * 0.95, window

    return None, 0.0, label_part
