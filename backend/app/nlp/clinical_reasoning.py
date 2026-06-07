from __future__ import annotations

from collections import defaultdict

from app.nlp.marker_categories import ORGAN_SYSTEM, category_for


def _abnormal(f: dict) -> bool:
    return f.get("severity") not in (None, "Normal", "Mild")


def _flag(findings: list[dict], markers: set[str], status: str | None = None) -> bool:
    for f in findings:
        if f.get("marker") not in markers:
            continue
        if status and f.get("status") != status:
            continue
        if _abnormal(f) or (status and f.get("status") == status):
            return True
    return False


def build_reasoning_chain(findings: list[dict]) -> list[str]:
    """Explainable multi-step clinical reasoning narrative."""
    chain: list[str] = []

    markers_found = {f["marker"] for f in findings if f.get("value") is not None}
    chain.append(
        f"Extracted {len(markers_found)} laboratory markers from document using "
        f"universal alias resolution and OCR-robust parsing."
    )

    # Metabolic syndrome pattern
    metabolic_markers = {"FBS", "PPBS", "HbA1c", "Triglyceride", "HDL"}
    high_glucose = _flag(findings, {"FBS", "PPBS", "HbA1c"}, "High")
    high_tg = _flag(findings, {"Triglyceride"}, "High")
    low_hdl = _flag(findings, {"HDL"}, "Low")

    if high_glucose and (high_tg or low_hdl):
        chain.append(
            "Pattern analysis: concurrent hyperglycemia with atherogenic lipid changes "
            "suggests metabolic syndrome / insulin resistance risk."
        )

    # CKD pattern
    if _flag(findings, {"Creatinine", "BUN", "Urea"}, "High") or _flag(
        findings, {"eGFR"}, "Low"
    ):
        chain.append(
            "Renal axis: elevated waste markers or reduced eGFR pattern indicates "
            "possible kidney function impairment — correlate with urine studies and BP."
        )

    # Nutritional deficiency cluster
    vit_low = sum(
        1
        for f in findings
        if f.get("marker") in {"Vitamin D", "Vitamin B12", "Folate", "Iron", "Ferritin"}
        and f.get("status") == "Low"
    )
    if vit_low >= 2:
        chain.append(
            "Nutritional cluster: multiple micronutrient/iron markers below reference "
            "suggests broad nutritional deficiency pattern."
        )

    # Hepatic
    if _flag(findings, {"ALT", "AST", "GGT", "ALP"}, "High"):
        chain.append(
            "Hepatobiliary signal: transaminase or cholestatic enzyme elevation — "
            "review alcohol, medications, and viral hepatitis risk factors."
        )

    # Thyroid
    if _flag(findings, {"TSH"}, "High"):
        chain.append("Endocrine: TSH elevation pattern consistent with hypothyroidism risk.")
    elif _flag(findings, {"TSH"}, "Low"):
        chain.append("Endocrine: suppressed TSH pattern — consider hyperthyroid evaluation.")

    # Inflammation / emergency
    critical = [f for f in findings if f.get("severity") == "Critical"]
    if critical:
        chain.append(
            f"Alert: {len(critical)} critical-grade result(s) detected — "
            "prioritize urgent clinical review."
        )

    if len(chain) == 1:
        chain.append(
            "No multi-marker syndromic patterns detected; individual findings "
            "interpreted against reference intervals."
        )

    return chain


def analyze_organ_systems(findings: list[dict]) -> dict[str, dict]:
    """Organ-system risk panels for frontend visualization."""
    panels: dict[str, dict] = {}

    for organ, markers in ORGAN_SYSTEM.items():
        relevant = [f for f in findings if f.get("marker") in markers]
        if not relevant:
            panels[organ] = {
                "status": "no_data",
                "risk_score": 0,
                "markers_analyzed": 0,
                "abnormal_count": 0,
            }
            continue

        abnormal = [f for f in relevant if _abnormal(f)]
        critical = [f for f in relevant if f.get("severity") == "Critical"]

        if critical:
            status = "critical"
            risk = min(100, 70 + len(critical) * 10)
        elif len(abnormal) >= 2:
            status = "high"
            risk = min(85, 45 + len(abnormal) * 12)
        elif len(abnormal) == 1:
            status = "moderate"
            risk = 35
        else:
            status = "normal"
            risk = 10

        panels[organ] = {
            "status": status,
            "risk_score": risk,
            "markers_analyzed": len(relevant),
            "abnormal_count": len(abnormal),
            "critical_count": len(critical),
        }

    return panels


def detect_emergency_flags(findings: list[dict]) -> list[str]:
    flags: list[str] = []
    for f in findings:
        if f.get("severity") != "Critical":
            continue
        m = f.get("marker")
        if m in {"Potassium", "Sodium", "Calcium"}:
            flags.append(f"Critical electrolyte disturbance: {m}")
        elif m in {"D-Dimer"}:
            flags.append("Critical D-Dimer elevation — clinical correlation required")
        elif m in {"FBS", "HbA1c"}:
            flags.append("Critical glucose marker elevation")
        elif m in {"Creatinine", "eGFR"}:
            flags.append("Critical renal function signal")
        else:
            flags.append(f"Critical result: {m}")

    return flags[:5]


def build_category_summary(findings: list[dict]) -> dict[str, dict]:
    by_cat: dict[str, list[dict]] = defaultdict(list)
    for f in findings:
        by_cat[category_for(f.get("marker", ""))].append(f)

    summary: dict[str, dict] = {}
    for cat, items in by_cat.items():
        abnormal = sum(1 for f in items if _abnormal(f))
        summary[cat] = {
            "status": "abnormal" if abnormal else "normal",
            "markers_found": len(items),
            "abnormal_count": abnormal,
        }
    return summary


def compute_global_confidence(findings: list[dict]) -> float:
    if not findings:
        return 0.0
    scores = [f.get("confidence", 0.8) for f in findings]
    return round(sum(scores) / len(scores), 2)
