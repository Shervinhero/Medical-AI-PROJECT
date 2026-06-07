from __future__ import annotations

import logging
from typing import Literal

import torch
import torch.nn as nn
from torchvision import models

from ai.config import CLASS_NAMES, CLASS_TO_IDX

logger = logging.getLogger("medical_ai.radiology.model")

ArchitectureName = Literal["resnet50", "densenet121", "efficientnet_b0"]


def build_model(
    architecture: ArchitectureName,
    num_classes: int | None = None,
) -> nn.Module:
    num_classes = num_classes or len(CLASS_NAMES)
    """Transfer-learning classifier with ImageNet backbone."""
    arch = architecture.lower()
    if arch == "resnet50":
        weights = models.ResNet50_Weights.IMAGENET1K_V2
        model = models.resnet50(weights=weights)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, num_classes),
        )
        model._gradcam_target = "layer4"  # type: ignore[attr-defined]
    elif arch == "densenet121":
        weights = models.DenseNet121_Weights.IMAGENET1K_V1
        model = models.densenet121(weights=weights)
        in_features = model.classifier.in_features
        model.classifier = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, num_classes),
        )
        model._gradcam_target = "features"  # type: ignore[attr-defined]
    elif arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.IMAGENET1K_V1
        model = models.efficientnet_b0(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(in_features, num_classes),
        )
        model._gradcam_target = "features"  # type: ignore[attr-defined]
    else:
        raise ValueError(f"Unknown architecture: {architecture}")

    logger.info("built_model arch=%s classes=%s", architecture, num_classes)
    return model


def get_device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def load_checkpoint(path: str, device: torch.device | None = None) -> tuple[nn.Module, dict]:
    device = device or get_device()
    payload = torch.load(path, map_location=device, weights_only=False)
    arch = payload.get("architecture", "resnet50")
    num_classes = int(payload.get("num_classes", len(CLASS_NAMES)))
    model = build_model(arch, num_classes=num_classes)
    model.load_state_dict(payload["model_state_dict"])
    model.to(device)
    model.eval()
    return model, payload
