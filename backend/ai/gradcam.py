from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms

logger = logging.getLogger("medical_ai.radiology.gradcam")


class GradCAM:
    """Grad-CAM for torchvision classifiers."""

    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.target_layer = target_layer
        self.activations: torch.Tensor | None = None
        self.gradients: torch.Tensor | None = None
        target_layer.register_forward_hook(self._save_activation)
        target_layer.register_full_backward_hook(self._save_gradient)

    def _save_activation(self, _module, _input, output):
        self.activations = output.detach()

    def _save_gradient(self, _module, _grad_input, grad_output):
        self.gradients = grad_output[0].detach()

    def generate(self, input_tensor: torch.Tensor, class_idx: int) -> np.ndarray:
        self.model.zero_grad()
        logits = self.model(input_tensor)
        score = logits[0, class_idx]
        score.backward()

        assert self.activations is not None and self.gradients is not None
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = torch.relu(cam)
        cam = cam.squeeze().cpu().numpy()
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-9)
        return cam


def _get_target_layer(model: nn.Module, architecture: str) -> nn.Module:
    arch = architecture.lower()
    if arch == "resnet50":
        return model.layer4
    if arch in ("densenet121", "efficientnet_b0"):
        return model.features
    raise ValueError(architecture)


def generate_gradcam(
    model: nn.Module,
    image_path: Path,
    architecture: str,
    class_idx: int,
    image_size: int,
    device: torch.device,
) -> tuple[np.ndarray, Path | None]:
    """Return CAM array and optional saved overlay path."""
    transform = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    pil = Image.open(image_path).convert("RGB")
    tensor = transform(pil).unsqueeze(0).to(device)

    target = _get_target_layer(model, architecture)
    cam_engine = GradCAM(model, target)
    cam = cam_engine.generate(tensor, class_idx)

    # Resize CAM to original
    cam_img = Image.fromarray(np.uint8(cam * 255)).resize(pil.size, Image.BILINEAR)
    cam_np = np.asarray(cam_img, dtype=np.float32) / 255.0

    return cam_np, None


def save_heatmap_overlay(
    image_path: Path,
    cam: np.ndarray,
    output_path: Path,
    alpha: float = 0.45,
) -> Path:
    """Save JET colormap overlay for UI."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output_path.parent.mkdir(parents=True, exist_ok=True)
    original = np.asarray(Image.open(image_path).convert("RGB"))
    if cam.shape != original.shape[:2]:
        cam = np.asarray(
            Image.fromarray(np.uint8(cam * 255)).resize(
                (original.shape[1], original.shape[0]), Image.BILINEAR
            ),
            dtype=np.float32,
        ) / 255.0

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.imshow(original)
    ax.imshow(cam, cmap="jet", alpha=alpha)
    ax.axis("off")
    fig.tight_layout(pad=0)
    fig.savefig(output_path, dpi=120, bbox_inches="tight", pad_inches=0)
    plt.close(fig)
    logger.info("heatmap_saved path=%s", output_path)
    return output_path
