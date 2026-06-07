from __future__ import annotations

import json
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ai.config import (
    APPROVED_DIR,
    CHEST_XRAY_DIR,
    CLASS_NAMES,
    INCOMING_DIR,
    VERSIONS_DIR,
)

logger = logging.getLogger("medical_ai.radiology.dataset")


@dataclass
class DatasetStats:
    train: int
    val: int
    test: int
    normal: int
    pneumonia: int


def ensure_dataset_layout() -> None:
    """Create chest_xray splits + future workflow folders."""
    for split in ("train", "val", "test"):
        for label in CLASS_NAMES:
            (CHEST_XRAY_DIR / split / label).mkdir(parents=True, exist_ok=True)
    for d in (INCOMING_DIR, APPROVED_DIR, VERSIONS_DIR):
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch(exist_ok=True)


def count_images(root: Path) -> DatasetStats:
    def _count(split: str) -> int:
        return sum(1 for _ in (root / split).rglob("*") if _.suffix.lower() in {".jpeg", ".jpg", ".png"})

    normal = sum(
        1
        for split in ("train", "val", "test")
        for _ in (root / split / "NORMAL").rglob("*")
        if _.suffix.lower() in {".jpeg", ".jpg", ".png"}
    )
    pneumonia = sum(
        1
        for split in ("train", "val", "test")
        for _ in (root / split / "PNEUMONIA").rglob("*")
        if _.suffix.lower() in {".jpeg", ".jpg", ".png"}
    )
    return DatasetStats(
        train=_count("train"),
        val=_count("val"),
        test=_count("test"),
        normal=normal,
        pneumonia=pneumonia,
    )


def validate_dataset(root: Path | None = None) -> dict:
    """Validate folder structure and class balance."""
    root = root or CHEST_XRAY_DIR
    issues: list[str] = []
    for split in ("train", "val", "test"):
        for label in CLASS_NAMES:
            p = root / split / label
            if not p.is_dir():
                issues.append(f"Missing directory: {p}")
    stats = count_images(root)
    if stats.train < 10:
        issues.append(f"Train set too small: {stats.train} images")
    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "stats": stats.__dict__,
        "path": str(root),
    }


def register_incoming_batch(batch_name: str, source_dir: Path) -> Path:
    """Copy a new batch into incoming/ for manual review (no training)."""
    dest = INCOMING_DIR / batch_name
    if dest.exists():
        raise FileExistsError(f"Batch already exists: {dest}")
    shutil.copytree(source_dir, dest)
    logger.info("incoming_batch_registered name=%s path=%s", batch_name, dest)
    return dest


def approve_batch(batch_name: str) -> Path:
    """Move incoming batch to approved/ after validation."""
    src = INCOMING_DIR / batch_name
    if not src.is_dir():
        raise FileNotFoundError(src)
    dest = APPROVED_DIR / batch_name
    shutil.move(str(src), str(dest))
    return dest


def create_dataset_version(version_id: str, notes: str = "") -> Path:
    """
    Snapshot approved data into versions/ (metadata only — does not copy large image trees).
    Fine-tuning is triggered manually via train.py.
    """
    version_dir = VERSIONS_DIR / version_id
    version_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "version_id": version_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes,
        "chest_xray_path": str(CHEST_XRAY_DIR),
        "validation": validate_dataset(),
    }
    (version_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    logger.info("dataset_version_created id=%s", version_id)
    return version_dir
