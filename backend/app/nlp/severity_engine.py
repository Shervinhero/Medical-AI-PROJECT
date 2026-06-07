from __future__ import annotations

from dataclasses import dataclass

from app.nlp.medical_ranges import Range


@dataclass(frozen=True)
class SeverityResult:
    status: str
    severity: str


def classify(value: float | None, ref: Range) -> SeverityResult:
    if value is None:
        return SeverityResult(status="Unknown", severity="Normal")

    low = ref.low
    high = ref.high

    if low is not None and value < low:
        delta = (low - value) / max(low, 1e-6)
        if delta > 0.5:
            return SeverityResult("Low", "Critical")
        if delta > 0.3:
            return SeverityResult("Low", "High")
        if delta > 0.15:
            return SeverityResult("Low", "Moderate")
        return SeverityResult("Low", "Mild")

    if high is not None and value > high:
        delta = (value - high) / max(high, 1e-6)
        if delta > 0.5:
            return SeverityResult("High", "Critical")
        if delta > 0.25:
            return SeverityResult("High", "High")
        if delta > 0.1:
            return SeverityResult("High", "Moderate")
        return SeverityResult("High", "Mild")

    return SeverityResult("Normal", "Normal")

