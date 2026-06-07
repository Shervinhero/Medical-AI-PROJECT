from __future__ import annotations

import logging
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

logger = logging.getLogger("medical_ai.radiology.evaluation")


@torch.no_grad()
def evaluate_model(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
    class_names: tuple[str, ...],
    criterion: nn.Module | None = None,
) -> dict[str, Any]:
    model.eval()
    all_preds: list[int] = []
    all_labels: list[int] = []
    total_loss = 0.0
    if criterion is None:
        criterion = nn.CrossEntropyLoss()

    for images, labels in loader:
        images = images.to(device)
        labels = labels.to(device)
        logits = model(images)
        loss = criterion(logits, labels)
        total_loss += loss.item() * images.size(0)
        preds = logits.argmax(dim=1)
        all_preds.extend(preds.cpu().tolist())
        all_labels.extend(labels.cpu().tolist())

    n = max(len(all_labels), 1)
    accuracy = sum(p == l for p, l in zip(all_preds, all_labels)) / n

    metrics: dict[str, Any] = {
        "loss": total_loss / n,
        "accuracy": round(accuracy, 4),
        "samples": n,
        "per_class": {},
    }

    f1_scores: list[float] = []
    for i, name in enumerate(class_names):
        tp = sum(1 for p, l in zip(all_preds, all_labels) if p == i and l == i)
        fp = sum(1 for p, l in zip(all_preds, all_labels) if p == i and l != i)
        fn = sum(1 for p, l in zip(all_preds, all_labels) if p != i and l == i)
        precision = tp / (tp + fp + 1e-9)
        recall = tp / (tp + fn + 1e-9)
        f1 = 2 * precision * recall / (precision + recall + 1e-9)
        f1_scores.append(f1)
        metrics["per_class"][name] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": sum(1 for l in all_labels if l == i),
        }

    metrics["macro_f1"] = round(float(np.mean(f1_scores)), 4) if f1_scores else 0.0

    k = len(class_names)
    cm = np.zeros((k, k), dtype=int)
    for p, l in zip(all_preds, all_labels):
        cm[l, p] += 1
    metrics["confusion_matrix"] = cm.tolist()
    metrics["confusion_matrix_labels"] = list(class_names)

    logger.info(
        "eval accuracy=%.4f macro_f1=%.4f loss=%.4f",
        metrics["accuracy"],
        metrics["macro_f1"],
        metrics["loss"],
    )
    return metrics
