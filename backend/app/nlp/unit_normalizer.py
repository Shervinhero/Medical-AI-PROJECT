from __future__ import annotations

import re

"""
Unit detection and normalization to canonical units used in medical_ranges.
"""

UNIT_ALIASES: dict[str, str] = {
    "mg/dl": "mg/dL",
    "mg%": "mg/dL",
    "mmol/l": "mmol/L",
    "meq/l": "mEq/L",
    "iu/l": "IU/L",
    "u/l": "U/L",
    "ul": "U/L",
    "ng/ml": "ng/mL",
    "pg/ml": "pg/mL",
    "ug/dl": "ug/dL",
    "µg/dl": "ug/dL",
    "miu/l": "mIU/L",
    "uiu/ml": "uIU/mL",
    "umol/l": "umol/L",
    "µmol/l": "umol/L",
    "g/dl": "g/dL",
    "g/l": "G/l",
    "g/1": "G/l",
    "k/ul": "x10^3/uL",
    "10^3/ul": "x10^3/uL",
    "x10e3/ul": "x10^3/uL",
    "%": "%",
}

# Convert value to mg/dL where applicable (canonical storage for glucose etc.)
CONVERT_TO_MG_DL: dict[str, float] = {
    "mmol/L": 18.0,  # glucose
}


def normalize_unit(raw: str | None) -> str | None:
    if not raw:
        return None
    key = raw.strip().lower().replace(" ", "")
    return UNIT_ALIASES.get(key, raw.strip())


def extract_unit_from_line(line: str) -> str | None:
    patterns = [
        r"(mg/dL|mg/dl|mmol/L|mmol/l|IU/L|iu/l|U/L|u/l|ng/mL|ng/ml|pg/mL|pg/ml|"
        r"mIU/L|miu/l|uIU/mL|uiu/ml|g/dL|g/dl|G/l|g/l|ug/dL|µg/dL|umol/L|µmol/L|"
        r"mEq/L|meq/l|%)",
    ]
    for p in patterns:
        m = re.search(p, line, re.I)
        if m:
            return normalize_unit(m.group(1))
    return None


def normalize_value(marker: str, value: float, from_unit: str | None, to_unit: str) -> float:
    """Convert numeric value between compatible units when possible."""
    if not from_unit or from_unit == to_unit:
        return value
    fu = from_unit.lower()
    tu = to_unit.lower()

    if marker in {"FBS", "RBS", "PPBS", "Mean Blood Glucose"}:
        if fu == "mmol/l" and tu == "mg/dl":
            return round(value * 18.0, 2)

    if marker in {"Creatinine"} and fu == "umol/l" and tu == "mg/dl":
        return round(value / 88.4, 3)

    return value
