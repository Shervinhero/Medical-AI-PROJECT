from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from ai.class_weights import compute_class_weights
from ai.config import (
    ARCHITECTURES,
    BATCH_SIZE,
    BEST_CHECKPOINT,
    BEST_METADATA,
    CLASS_NAMES,
    EARLY_STOPPING_PATIENCE,
    IMAGE_SIZE,
    LEARNING_RATE,
    MODEL_DIR,
    NUM_EPOCHS,
    NUM_WORKERS,
    RUNS_DIR,
    TRAIN_DATA_DIR,
)
from ai.evaluation import evaluate_model
from ai.model import build_model, get_device
from ai.unified_dataset import build_unified_dataset, validate_unified_dataset

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("medical_ai.radiology.train")


def _dataloaders(
    image_size: int, data_dir: Path | None = None
) -> tuple[DataLoader, DataLoader, DataLoader]:
    root = data_dir or TRAIN_DATA_DIR
    train_tf = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(8),
            transforms.ColorJitter(brightness=0.1, contrast=0.1),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )
    train_ds = datasets.ImageFolder(root / "train", train_tf)
    val_ds = datasets.ImageFolder(root / "val", eval_tf)
    test_ds = datasets.ImageFolder(root / "test", eval_tf)

    if set(train_ds.classes) != set(CLASS_NAMES):
        raise ValueError(f"Expected classes {CLASS_NAMES}, got {train_ds.classes}")

    kw: dict = {"num_workers": NUM_WORKERS, "pin_memory": torch.cuda.is_available()}
    if NUM_WORKERS > 0:
        kw["persistent_workers"] = True

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True, **kw)
    val_loader = DataLoader(val_ds, batch_size=BATCH_SIZE, shuffle=False, **kw)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, **kw)
    return train_loader, val_loader, test_loader


def train_architecture(
    architecture: str,
    train_loader: DataLoader,
    val_loader: DataLoader,
    class_weights: torch.Tensor,
    device: torch.device,
) -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    run_dir = RUNS_DIR / f"{architecture}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    num_classes = len(CLASS_NAMES)
    model = build_model(architecture, num_classes=num_classes).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device))
    optimizer = AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=1e-4)
    scheduler = ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=2)

    best_val_loss = float("inf")
    best_val_acc = 0.0
    patience_counter = 0
    history: list[dict] = []

    for epoch in range(1, NUM_EPOCHS + 1):
        model.train()
        train_loss = 0.0
        n_train = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * images.size(0)
            n_train += images.size(0)

        val_metrics = evaluate_model(
            model,
            val_loader,
            device,
            CLASS_NAMES,
            criterion=criterion,
        )
        scheduler.step(val_metrics["loss"])
        epoch_log = {
            "epoch": epoch,
            "train_loss": train_loss / max(n_train, 1),
            "val_loss": val_metrics["loss"],
            "val_accuracy": val_metrics["accuracy"],
            "val_macro_f1": val_metrics.get("macro_f1"),
        }
        history.append(epoch_log)
        logger.info(
            "[%s] epoch=%s train_loss=%.4f val_loss=%.4f val_acc=%.4f macro_f1=%.4f",
            architecture,
            epoch,
            epoch_log["train_loss"],
            val_metrics["loss"],
            val_metrics["accuracy"],
            val_metrics.get("macro_f1", 0),
        )

        improved = val_metrics["accuracy"] > best_val_acc or (
            val_metrics["accuracy"] == best_val_acc and val_metrics["loss"] < best_val_loss
        )
        if improved:
            best_val_acc = val_metrics["accuracy"]
            best_val_loss = val_metrics["loss"]
            patience_counter = 0
            torch.save(
                {
                    "architecture": architecture,
                    "model_state_dict": model.state_dict(),
                    "val_metrics": val_metrics,
                    "epoch": epoch,
                    "image_size": IMAGE_SIZE,
                    "num_classes": num_classes,
                    "class_names": list(CLASS_NAMES),
                },
                run_dir / "best.pt",
            )
        else:
            patience_counter += 1
            if patience_counter >= EARLY_STOPPING_PATIENCE:
                logger.info("[%s] early stopping at epoch %s", architecture, epoch)
                break

    (run_dir / "history.json").write_text(json.dumps(history, indent=2))
    best_ckpt = run_dir / "best.pt"
    return {
        "architecture": architecture,
        "run_dir": str(run_dir),
        "checkpoint": str(best_ckpt) if best_ckpt.is_file() else None,
        "best_val_accuracy": best_val_acc,
        "best_val_loss": best_val_loss,
        "history": history,
    }


def main() -> None:
    logger.info("Building unified 3-class dataset...")
    manifest = build_unified_dataset(clean=False)
    validation = validate_unified_dataset()
    logger.info("unified_dataset: %s", json.dumps(manifest["by_split"]))
    if not validation["valid"]:
        logger.error("Dataset invalid: %s", validation["issues"])
        sys.exit(1)

    train_loader, val_loader, test_loader = _dataloaders(IMAGE_SIZE)
    device = get_device()
    logger.info("device=%s classes=%s", device, CLASS_NAMES)

    class_weights = compute_class_weights(train_loader.dataset, len(CLASS_NAMES))
    logger.info(
        "Using weighted CrossEntropyLoss for class imbalance (TUBERCULOSIS minority)."
    )

    comparison: list[dict] = []
    for arch in ARCHITECTURES:
        logger.info("=== Training %s ===", arch)
        result = train_architecture(arch, train_loader, val_loader, class_weights, device)
        if result["checkpoint"]:
            from ai.model import load_checkpoint

            model, _payload = load_checkpoint(result["checkpoint"], device)
            test_metrics = evaluate_model(
                model, test_loader, device, CLASS_NAMES
            )
            result["test_metrics"] = test_metrics
        comparison.append(result)

    trained = [r for r in comparison if r.get("checkpoint")]
    if not trained:
        logger.error("No model trained successfully")
        sys.exit(1)

    best = max(trained, key=lambda r: r["best_val_accuracy"])
    logger.info(
        "Best architecture: %s (val_acc=%.4f)",
        best["architecture"],
        best["best_val_accuracy"],
    )

    import shutil

    shutil.copy2(best["checkpoint"], BEST_CHECKPOINT)
    metadata = {
        "version": datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"),
        "architecture": best["architecture"],
        "image_size": IMAGE_SIZE,
        "num_classes": len(CLASS_NAMES),
        "class_names": list(CLASS_NAMES),
        "class_weighting": "weighted_cross_entropy",
        "best_val_accuracy": best["best_val_accuracy"],
        "test_metrics": best.get("test_metrics"),
        "comparison": [
            {
                "architecture": r["architecture"],
                "val_accuracy": r["best_val_accuracy"],
                "test_accuracy": (r.get("test_metrics") or {}).get("accuracy"),
            }
            for r in comparison
        ],
        "dataset": validation,
        "unified_manifest": manifest,
    }
    BEST_METADATA.write_text(json.dumps(metadata, indent=2))
    logger.info("Saved production model → %s", BEST_CHECKPOINT)

    # Post-train evaluation report
    from ai.run_evaluation import run_full_evaluation

    run_full_evaluation()


if __name__ == "__main__":
    main()
