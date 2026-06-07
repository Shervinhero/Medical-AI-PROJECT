from __future__ import annotations

from collections import Counter


def possible_condition_for_marker(marker: str, value: float | None, status: str) -> str | None:
    if value is None or status == "Normal":
        return None

    # Diabetes / glucose
    if marker == "HbA1c" and value >= 6.5:
        return "Diabetes Mellitus"
    if marker in {"FBS", "RBS", "PPBS"} and status == "High":
        return "Hyperglycemia / Diabetes Risk"

    # Lipids
    if marker in {"LDL", "Non-HDL Cholesterol", "ApoB"} and status == "High":
        return "Atherogenic Lipoprotein Risk"
    if marker == "Triglyceride" and status == "High":
        return "Hypertriglyceridemia Risk"
    if marker == "HDL" and status == "Low":
        return "Low Protective HDL Risk"

    # Kidney
    if marker in {"Creatinine", "BUN", "Urea"} and status == "High":
        return "Renal Function Impairment Risk"
    if marker == "eGFR" and status == "Low":
        return "Reduced Filtration (CKD risk)"

    # Liver
    if marker in {"ALT", "AST", "GGT", "ALP"} and status == "High":
        return "Hepatic Injury / Cholestasis Signal"

    # Thyroid
    if marker == "TSH" and status == "High":
        return "Hypothyroidism Risk"
    if marker == "TSH" and status == "Low":
        return "Hyperthyroidism Risk"

    # Vitamins / iron
    if marker == "Vitamin D" and status == "Low":
        return "Vitamin D Deficiency"
    if marker == "Vitamin B12" and status == "Low":
        return "Vitamin B12 Deficiency"
    if marker in {"Ferritin", "Iron"} and status == "Low":
        return "Iron Deficiency Risk"

    # Inflammation / thrombosis
    if marker in {"CRP", "hsCRP"} and status == "High":
        return "Inflammation Signal"
    if marker == "D-Dimer" and status == "High":
        return "Thrombosis Signal (clinical correlation)"

    return None


def detect_possible_conditions(findings: list[dict]) -> list[str]:
    """
    Produces a ranked list of top concerns from structured findings.
    This is intentionally heuristic and explainable (regex-engine friendly),
    and can be replaced by an ML classifier later.
    """
    concerns: list[str] = []

    for f in findings:
        marker = f.get("marker")
        value = f.get("value")
        sev = f.get("severity")
        status = f.get("status")
        if value is None:
            continue

        if marker in {"FBS", "RBS", "PPBS", "HbA1c"} and status == "High":
            concerns.append("Diabetes / Hyperglycemia Risk")
        if marker in {"LDL", "Triglyceride", "Total Cholesterol", "Non-HDL Cholesterol"} and status == "High":
            concerns.append("Cardiovascular Risk / Dyslipidemia")
        if marker in {"hsCRP", "CRP"} and status == "High":
            concerns.append("Inflammation / Infection Signal")
        if marker in {"Creatinine", "BUN", "Urea", "eGFR"} and sev in {"High", "Critical"}:
            concerns.append("Renal Function Impairment Risk")
        if marker in {"ALT", "AST", "GGT", "ALP", "Total Bilirubin"} and sev in {"High", "Critical"}:
            concerns.append("Hepatic Injury / Cholestasis Signal")
        if marker == "Vitamin D" and status == "Low":
            concerns.append("Vitamin D Deficiency")
        if marker == "Vitamin B12" and status == "Low":
            concerns.append("Vitamin B12 Deficiency")
        if marker == "TSH" and status == "High":
            concerns.append("Hypothyroidism Risk")
        if marker in {"Hemoglobin", "Ferritin", "Iron"} and status == "Low":
            concerns.append("Anemia / Iron Deficiency Risk")
        if marker in {"Potassium", "Sodium"} and sev in {"High", "Critical"}:
            concerns.append("Electrolyte Emergency Risk")
        if marker == "D-Dimer" and sev in {"High", "Critical"}:
            concerns.append("Thromboembolic Risk Signal")

    # Syndromic boosts from multi-marker context
    markers = {f.get("marker") for f in findings}
    if {"FBS", "HbA1c"} & markers and any(
        f.get("marker") in {"FBS", "HbA1c"} and f.get("status") == "High" for f in findings
    ):
        if {"Triglyceride"} & markers:
            concerns.append("Metabolic Syndrome Pattern")
    if {"Creatinine", "eGFR"} & markers:
        cr_high = any(
            f.get("marker") in {"Creatinine", "BUN"} and f.get("status") == "High"
            for f in findings
        )
        egfr_low = any(f.get("marker") == "eGFR" and f.get("status") == "Low" for f in findings)
        if cr_high or egfr_low:
            concerns.append("Chronic Kidney Disease Pattern")

    ranked = [c for c, _ in Counter(concerns).most_common()]
    return ranked

