from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image
from torchvision import transforms

from ai.config import (
    BEST_CHECKPOINT,
    BEST_METADATA,
    CLASS_NAMES,
    IMAGE_SIZE,
    MODEL_DIR,
)
from ai.gradcam import generate_gradcam, save_heatmap_overlay
from ai.image_analysis import analyze_image_quality, estimate_affected_side
from ai.model import get_device, load_checkpoint
from ai.report_generator import generate_radiology_report

logger = logging.getLogger("medical_ai.radiology.predict")


def _checkpoint_available() -> bool:
    return BEST_CHECKPOINT.is_file()


def get_model_info() -> dict[str, Any]:
    if BEST_METADATA.is_file():
        return json.loads(BEST_METADATA.read_text())
    return {"status": "not_trained", "path": str(BEST_CHECKPOINT)}


def _preprocess(image_path: Path, image_size: int) -> torch.Tensor:
    transform = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    img = Image.open(image_path).convert("RGB")
    return transform(img).unsqueeze(0)


def analyze_chest_xray(
    image_path: Path,
    *,
    heatmap_output: Path | None = None,
) -> dict[str, Any]:
    """
    Full radiology pipeline: classify + QC + Grad-CAM + structured report.
    Requires trained checkpoint at models/radiology/best.pt
    """
    image_path = Path(image_path)
    if not image_path.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")

    if not _checkpoint_available():
        raise FileNotFoundError(
            f"No trained model at {BEST_CHECKPOINT}. "
            "Run: cd backend && python -m ai.train"
        )

    device = get_device()
    model, meta = load_checkpoint(str(BEST_CHECKPOINT), device)
    architecture = meta.get("architecture", "resnet50")
    image_size = int(meta.get("image_size", IMAGE_SIZE))
    model_version = meta.get("version", "unknown")

    tensor = _preprocess(image_path, image_size).to(device)
    with torch.no_grad():
        logits = model(tensor)
        probs = torch.softmax(logits, dim=1)[0].cpu().numpy()

    class_idx = int(np.argmax(probs))
    diagnosis = CLASS_NAMES[class_idx]
    confidence = float(probs[class_idx])

    # Grad-CAM (gradients on; BN in eval mode)
    model.eval()
    for param in model.parameters():
        param.requires_grad = True
    cam, _ = generate_gradcam(
        model, image_path, architecture, class_idx, image_size, device
    )
    affected_side = estimate_affected_side(cam)

    heatmap_path: str | None = None
    if heatmap_output:
        saved = save_heatmap_overlay(image_path, cam, heatmap_output)
        heatmap_path = str(saved)

    analysis = analyze_image_quality(image_path, diagnosis, confidence)
    analysis["abnormality_localization"] = {
        "method": "Grad-CAM",
        "affected_side": affected_side,
        "heatmap_available": heatmap_path is not None,
    }
    prob_dist = {
        CLASS_NAMES[i]: round(float(probs[i]), 4) for i in range(len(CLASS_NAMES))
    }
    analysis["class_probabilities"] = prob_dist
    analysis["probability_distribution"] = prob_dist

    report = generate_radiology_report(
        filename=image_path.name,
        diagnosis=diagnosis,
        confidence=confidence,
        analysis=analysis,
        model_version=model_version,
        affected_side=affected_side,
    )

    return {
        "diagnosis": diagnosis,
        "confidence": confidence,
        "confidence_percent": round(confidence * 100, 1),
        "class_probabilities": prob_dist,
        "probability_distribution": prob_dist,
        "analysis": analysis,
        "report": report,
        "heatmap_path": heatmap_path,
        "model": {
            "architecture": architecture,
            "version": model_version,
            "checkpoint": str(BEST_CHECKPOINT),
        },
    }
