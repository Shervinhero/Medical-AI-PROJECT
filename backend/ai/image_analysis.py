from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger("medical_ai.radiology.image_analysis")


def _load_grayscale(path: Path) -> np.ndarray:
    from PIL import Image

    img = Image.open(path).convert("L")
    return np.asarray(img, dtype=np.float32)


def analyze_image_quality(image_path: Path, diagnosis: str, confidence: float) -> dict[str, Any]:
    """
    Technical + clinical image analysis (20+ insight fields).
    Uses classical CV; Grad-CAM side channel merged separately.
    """
    gray = _load_grayscale(image_path)
    h, w = gray.shape
    mean_brightness = float(gray.mean())
    contrast = float(gray.std())

    # Blur — variance of Laplacian (numpy only)
    gy, gx = np.gradient(gray)
    laplacian = np.gradient(gx, axis=1) + np.gradient(gy, axis=0)
    blur_score = float(np.var(laplacian))
    blur_detected = blur_score < 80.0
    blur_quality = "Sharp" if blur_score > 200 else "Acceptable" if blur_score > 80 else "Blurry"

    # Noise — mean absolute deviation from local mean (3x3 box)
    from numpy.lib.stride_tricks import sliding_window_view

    noise_estimate = 0.0
    if gray.shape[0] >= 3 and gray.shape[1] >= 3:
        windows = sliding_window_view(gray, (3, 3))
        local_mean = windows.mean(axis=(-2, -1))
        padded = np.pad(local_mean, ((1, 1), (1, 1)), mode="edge")
        noise_estimate = float(np.mean(np.abs(gray - padded)))
    else:
        noise_estimate = float(np.std(gray) * 0.1)

    # Exposure
    underexposed = mean_brightness < 50
    overexposed = mean_brightness > 200
    exposure_status = (
        "Underexposed" if underexposed else "Overexposed" if overexposed else "Adequate"
    )

    # Resolution
    megapixels = (h * w) / 1_000_000
    resolution_ok = min(h, w) >= 128
    resolution_label = (
        "High" if megapixels > 0.3 else "Medium" if megapixels > 0.05 else "Low"
    )

    # Orientation — chest X-rays typically landscape
    orientation_ok = w >= h
    orientation_label = "Landscape (expected)" if orientation_ok else "Portrait (verify)"

    # Lung field heuristic — central 70% region intensity
    y0, y1 = int(h * 0.15), int(h * 0.85)
    x0, x1 = int(w * 0.15), int(w * 0.85)
    lung_roi = gray[y0:y1, x0:x1]
    lung_mean = float(lung_roi.mean()) if lung_roi.size else mean_brightness
    lung_localized = 40 < lung_mean < 220

    # Quality composite 0–100
    quality_score = 100.0
    if blur_detected:
        quality_score -= 25
    if underexposed or overexposed:
        quality_score -= 20
    if not resolution_ok:
        quality_score -= 15
    if not orientation_ok:
        quality_score -= 5
    quality_score = max(0.0, min(100.0, quality_score))
    technical_quality = (
        "Excellent" if quality_score >= 85 else "Good" if quality_score >= 70 else "Fair" if quality_score >= 50 else "Poor"
    )

    # Severity / risk from diagnosis + confidence
    if diagnosis == "PNEUMONIA":
        severity = "High" if confidence >= 0.9 else "Moderate" if confidence >= 0.7 else "Low"
        risk_score = round(confidence * 100, 1)
    elif diagnosis == "TUBERCULOSIS":
        severity = "High" if confidence >= 0.85 else "Moderate" if confidence >= 0.65 else "Low"
        risk_score = round(confidence * 100, 1)
    else:
        severity = "Low" if confidence >= 0.85 else "Indeterminate"
        risk_score = round((1 - confidence) * 30, 1)

    findings = _build_findings(diagnosis, confidence, blur_detected, exposure_status, lung_localized)

    return {
        "image_quality_score": round(quality_score, 1),
        "blur_detection": {
            "detected": blur_detected,
            "score": round(blur_score, 2),
            "label": blur_quality,
        },
        "brightness": {
            "mean": round(mean_brightness, 2),
            "status": exposure_status,
        },
        "contrast": {"std": round(contrast, 2), "label": "High" if contrast > 50 else "Low"},
        "noise_estimation": round(noise_estimate, 4),
        "exposure_validation": exposure_status,
        "resolution": {
            "width": w,
            "height": h,
            "megapixels": round(megapixels, 3),
            "adequate": resolution_ok,
            "label": resolution_label,
        },
        "orientation_validation": orientation_label,
        "lung_localization": {
            "detected": lung_localized,
            "roi_mean_intensity": round(lung_mean, 2),
        },
        "severity": severity,
        "risk_score": risk_score,
        "technical_quality": technical_quality,
        "findings": findings,
        "recommendation": _recommendation(diagnosis, confidence, technical_quality),
        "ai_confidence_explanation": _confidence_explanation(diagnosis, confidence),
    }


def _build_findings(
    diagnosis: str,
    confidence: float,
    blur: bool,
    exposure: str,
    lung_ok: bool,
) -> list[str]:
    lines = []
    if diagnosis == "PNEUMONIA":
        lines.append(
            "AI detected pulmonary opacity patterns consistent with pneumonia."
        )
        if confidence >= 0.85:
            lines.append("High-confidence alveolar/interstitial pattern suggestion.")
    elif diagnosis == "TUBERCULOSIS":
        lines.append(
            "Patterns consistent with pulmonary tuberculosis detected "
            "(upper-lobe or cavitary features may be present)."
        )
        if confidence >= 0.85:
            lines.append("High-confidence TB-suggestive radiographic pattern.")
    else:
        lines.append(
            "No strong pneumonia or tuberculosis pattern detected in this projection."
        )
    if blur:
        lines.append("Image sharpness is suboptimal; interpretation confidence may be reduced.")
    if exposure != "Adequate":
        lines.append(f"Exposure: {exposure.lower()} — consider repeat acquisition.")
    if not lung_ok:
        lines.append("Central lung field not clearly localized; verify positioning.")
    return lines


def _recommendation(diagnosis: str, confidence: float, quality: str) -> str:
    if quality == "Poor":
        return "Repeat chest radiograph recommended due to technical quality limitations."
    if diagnosis == "TUBERCULOSIS" and confidence >= 0.65:
        return "Immediate specialist consultation and TB workup recommended per clinical protocol."
    if diagnosis == "PNEUMONIA" and confidence >= 0.7:
        return "Clinical evaluation and correlation with symptoms recommended."
    if diagnosis == "NORMAL" and confidence >= 0.85:
        return "No acute AI-flagged abnormality; routine follow-up per clinical judgment."
    return "Clinical evaluation recommended for definitive interpretation."


def _confidence_explanation(diagnosis: str, confidence: float) -> str:
    pct = confidence * 100
    return (
        f"The model assigned {pct:.1f}% probability to {diagnosis}. "
        "This reflects pattern similarity to training data (NORMAL, PNEUMONIA, TUBERCULOSIS) and should "
        "be combined with clinical context — not used as sole diagnostic criteria."
    )


def estimate_affected_side(heatmap: np.ndarray | None) -> str:
    """Heuristic: compare Grad-CAM mass in left vs right hemithorax."""
    if heatmap is None or heatmap.size == 0:
        return "Unknown"
    h, w = heatmap.shape
    mid = w // 2
    left = float(heatmap[:, :mid].sum())
    right = float(heatmap[:, mid:].sum())
    total = left + right + 1e-9
    if max(left, right) / total < 0.55:
        return "Bilateral / diffuse"
    return "Left predominant" if left > right else "Right predominant"
