from __future__ import annotations

import json
import logging
import random
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from ai import config as radiology_config
from ai.config import (
    BEST_CHECKPOINT,
    CLASS_NAMES,
    CONFUSION_MATRIX_IMAGE,
    EVALUATION_REPORT,
    IMAGE_SIZE,
)
from ai.evaluation import evaluate_model
from ai.model import get_device, load_checkpoint
from ai.predict import analyze_chest_xray

logger = logging.getLogger("medical_ai.radiology.run_evaluation")


def _plot_confusion_matrix(cm: list[list[int]], labels: list[str], out_path: Path) -> None:
    arr = np.array(cm)
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(arr, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels=labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels=labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            ax.text(j, i, str(arr[i, j]), ha="center", va="center", color="black")
    fig.colorbar(im)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def _sample_inference_tests(num_per_class: int = 2) -> list[dict]:
    """Run inference on random held-out test images per class."""
    results = []
    test_root = radiology_config.TRAIN_DATA_DIR / "test"
    rng = random.Random(42)
    for label in CLASS_NAMES:
        imgs = [
            p
            for p in (test_root / label).rglob("*")
            if p.suffix.lower() in {".jpeg", ".jpg", ".png"}
        ]
        rng.shuffle(imgs)
        for img in imgs[:num_per_class]:
            try:
                out = analyze_chest_xray(img)
                results.append(
                    {
                        "file": str(img.name),
                        "true_label": label,
                        "predicted": out["diagnosis"],
                        "confidence": out["confidence"],
                        "correct": out["diagnosis"] == label,
                        "probabilities": out.get("class_probabilities"),
                    }
                )
            except Exception as e:
                results.append({"file": str(img), "true_label": label, "error": str(e)})
    return results


def run_full_evaluation() -> dict:
    if not BEST_CHECKPOINT.is_file():
        raise FileNotFoundError(f"Missing checkpoint: {BEST_CHECKPOINT}")

    device = get_device()
    model, meta = load_checkpoint(str(BEST_CHECKPOINT), device)

    eval_tf = transforms.Compose(
        [
            transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    test_ds = datasets.ImageFolder(radiology_config.TRAIN_DATA_DIR / "test", eval_tf)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False)

    test_metrics = evaluate_model(model, test_loader, device, CLASS_NAMES)
    _plot_confusion_matrix(
        test_metrics["confusion_matrix"],
        test_metrics["confusion_matrix_labels"],
        CONFUSION_MATRIX_IMAGE,
    )

    sample_tests = _sample_inference_tests(num_per_class=3)

    report = {
        "checkpoint": str(BEST_CHECKPOINT),
        "architecture": meta.get("architecture"),
        "class_names": list(CLASS_NAMES),
        "test_metrics": test_metrics,
        "sample_inference": sample_tests,
        "confusion_matrix_image": str(CONFUSION_MATRIX_IMAGE),
    }
    EVALUATION_REPORT.write_text(json.dumps(report, indent=2))
    logger.info("evaluation_report → %s", EVALUATION_REPORT)
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    r = run_full_evaluation()
    print(json.dumps(r["test_metrics"], indent=2))
