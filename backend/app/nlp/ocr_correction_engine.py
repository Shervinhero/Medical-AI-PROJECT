from __future__ import annotations

import re

"""
OCR error correction for laboratory report text.
Applies character-level fixes and common lab-term reconstructions.
"""

CHAR_SUBSTITUTIONS = [
    (r"\b0(?=[A-Za-z])", "O"),  # 0 vs O at word start (careful)
    (r"(?<=[A-Za-z])0(?=[A-Za-z])", "o"),
    (r"\bl(?=[0-9])", "1"),
    (r"(?<=[0-9])l\b", "1"),
    (r"\bI(?=[0-9])", "1"),
    (r"rn", "m"),
    (r"vv", "w"),
    (r"ﬁ", "fi"),
    (r"ﬂ", "fl"),
]

MARKER_OCR_FIXES: dict[str, str] = {
    "hba1c": "hba1c",
    "hb alc": "hba1c",
    "hb a1c": "hba1c",
    "hb a lc": "hba1c",
    "hba lc": "hba1c",
    "a1c": "a1c",
    "fbs": "fbs",
    "f bs": "fbs",
    "fb s": "fbs",
    "creat1n1ne": "creatinine",
    "creatin1ne": "creatinine",
    "creat inine": "creatinine",
    "ch0lesterol": "cholesterol",
    "cho1esterol": "cholesterol",
    "trig1yceride": "triglyceride",
    "triglycer1de": "triglyceride",
    "hemog1obin": "hemoglobin",
    "hemoglob1n": "hemoglobin",
    "vitam1n d": "vitamin d",
    "vit d": "vitamin d",
    "v1t d": "vitamin d",
    "tsh": "tsh",
    "t sh": "tsh",
    "ldl": "ldl",
    "l dl": "ldl",
    "hdl": "hdl",
    "wbc": "wbc",
    "w bc": "wbc",
    "rbc": "rbc",
    "alt": "alt",
    "ast": "ast",
    "ggt": "ggt",
    "gg t": "ggt",
    # German OCR fragments
    "neutroph1le": "neutrophile",
    "lymphozyten": "lymphozyten",
    "harnstoff": "harnstoff",
    "kreatinin": "kreatinin",
    "blutbild": "blutbild",
    "negat1v": "negativ",
}


def correct_ocr_text(text: str) -> str:
    t = text.replace("\u00a0", " ")
    t = t.replace("—", "-").replace("–", "-")
    t = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", t)

    # Merge hyphenated line breaks common in PDF extraction
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
    t = re.sub(r"\n{3,}", "\n\n", t)

    lower = t.lower()
    for broken, fixed in MARKER_OCR_FIXES.items():
        lower = lower.replace(broken, fixed)

    # Re-apply to preserve case loosely via regex on original where possible
    for broken, fixed in MARKER_OCR_FIXES.items():
        t = re.sub(re.escape(broken), fixed, t, flags=re.I)

    for pattern, repl in CHAR_SUBSTITUTIONS:
        t = re.sub(pattern, repl, t)

    t = re.sub(r"[ \t]+", " ", t)
    return t.strip()


def reconstruct_lines(text: str) -> list[str]:
    """
    Split into logical lines and merge continuation lines (value on next line).
    """
    raw_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    merged: list[str] = []
    buffer = ""

    for ln in raw_lines:
        # Continuation: previous line had marker-like text, this line starts with number
        if buffer and re.match(r"^[\d<>.]", ln):
            merged.append(f"{buffer} {ln}")
            buffer = ""
            continue
        if buffer:
            merged.append(buffer)
        buffer = ln

    if buffer:
        merged.append(buffer)

    return merged
