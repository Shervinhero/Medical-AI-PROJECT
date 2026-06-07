from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def generate_radiology_report(
    *,
    filename: str,
    diagnosis: str,
    confidence: float,
    analysis: dict[str, Any],
    model_version: str,
    affected_side: str = "Unknown",
) -> dict[str, Any]:
    """Structured premium radiology report for API + UI."""
    confidence_pct = round(confidence * 100, 1)
    technical = analysis.get("technical_quality", "Unknown")
    severity = analysis.get("severity", "Unknown")
    findings = analysis.get("findings", [])
    recommendation = analysis.get("recommendation", "")

    narrative = (
        f"AI-assisted chest radiograph analysis of {filename}. "
        f"Primary impression: {diagnosis} ({confidence_pct}% confidence). "
        f"Technical quality: {technical}. Severity estimate: {severity}."
    )

    return {
        "report_type": "chest_xray_ai",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_version": model_version,
        "diagnosis": diagnosis,
        "confidence": confidence,
        "confidence_percent": confidence_pct,
        "findings": findings,
        "findings_text": " ".join(findings) if findings else "No specific findings generated.",
        "severity": severity,
        "technical_quality": technical,
        "recommendation": recommendation,
        "affected_side": affected_side,
        "narrative_summary": narrative,
        "structured_sections": {
            "clinical_impression": diagnosis,
            "confidence": f"{confidence_pct}%",
            "image_quality": analysis.get("image_quality_score"),
            "blur": analysis.get("blur_detection", {}),
            "brightness": analysis.get("brightness", {}),
            "contrast": analysis.get("contrast", {}),
            "noise": analysis.get("noise_estimation"),
            "exposure": analysis.get("exposure_validation"),
            "resolution": analysis.get("resolution", {}),
            "orientation": analysis.get("orientation_validation"),
            "lung_localization": analysis.get("lung_localization", {}),
            "risk_score": analysis.get("risk_score"),
            "explainability": analysis.get("ai_confidence_explanation"),
        },
        "disclaimer": (
            "AI-generated assistive report — not a substitute for radiologist interpretation. "
            "For research and decision-support only."
        ),
    }
