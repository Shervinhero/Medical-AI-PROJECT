from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import shutil
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from ai.config import (
    CHEST_XRAY_DIR,
    CLASS_NAMES,
    DATASET_ROOT,
    TUBERCULOSIS_DIR,
    UNIFIED_DATASET_DIR,
    TB_TRAIN_RATIO,
    TB_VAL_RATIO,
)

logger = logging.getLogger("medical_ai.radiology.unified_dataset")

IMAGE_SUFFIXES = {".jpeg", ".jpg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


@dataclass
class BuildStats:
    by_split: dict[str, dict[str, int]] = field(default_factory=dict)
    duplicates_skipped: int = 0
    total_copied: int = 0
    sources: dict[str, int] = field(default_factory=dict)


def _file_hash(path: Path, block_size: int = 65536) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while chunk := f.read(block_size):
            h.update(chunk)
    return h.hexdigest()


def _iter_images(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    out: list[Path] = []
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES:
            if "__MACOSX" in p.parts or p.name.startswith("._"):
                continue
            out.append(p)
    return out


def _resolve_tb_dirs() -> tuple[Path, Path]:
    """Find Normal and Tuberculosis folders under datasetMR/tuberculosis."""
    candidates_normal = [
        TUBERCULOSIS_DIR / "Normal",
        TUBERCULOSIS_DIR / "NORMAL",
        TUBERCULOSIS_DIR / "TB_Chest_Radiography_Database" / "Normal",
    ]
    candidates_tb = [
        TUBERCULOSIS_DIR / "Tuberculosis",
        TUBERCULOSIS_DIR / "TUBERCULOSIS",
        TUBERCULOSIS_DIR / "TB_Chest_Radiography_Database" / "Tuberculosis",
    ]
    normal_dir = next((p for p in candidates_normal if p.is_dir()), None)
    tb_dir = next((p for p in candidates_tb if p.is_dir()), None)
    if not normal_dir or not tb_dir:
        raise FileNotFoundError(
            f"Tuberculosis dataset not found under {TUBERCULOSIS_DIR}. "
            "Expected Normal/ and Tuberculosis/ subfolders."
        )
    return normal_dir, tb_dir


def _link_or_copy(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return
    try:
        os.link(src, dest)
    except OSError:
        shutil.copy2(src, dest)


def _split_tb_paths(paths: list[Path], seed: int = 42) -> dict[str, list[Path]]:
    """Stratified split for tuberculosis dataset folders."""
    rng = random.Random(seed)
    shuffled = paths.copy()
    rng.shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * TB_TRAIN_RATIO)
    n_val = int(n * TB_VAL_RATIO)
    return {
        "train": shuffled[:n_train],
        "val": shuffled[n_train : n_train + n_val],
        "test": shuffled[n_train + n_val :],
    }


def build_unified_dataset(
    output_dir: Path | None = None,
    *,
    clean: bool = False,
    seed: int = 42,
) -> dict:
    """
    Merge chest_xray (NORMAL, PNEUMONIA) + tuberculosis (→ NORMAL + TUBERCULOSIS)
    into unified_dataset with train/val/test and deduplication by content hash.
    """
    output = output_dir or UNIFIED_DATASET_DIR
    if clean and output.exists():
        shutil.rmtree(output)

    for split in ("train", "val", "test"):
        for label in CLASS_NAMES:
            (output / split / label).mkdir(parents=True, exist_ok=True)

    seen_hashes: set[str] = set()
    stats = BuildStats()
    stats.by_split = {s: {c: 0 for c in CLASS_NAMES} for s in ("train", "val", "test")}

    def ingest(path: Path, split: str, label: str, source: str) -> None:
        try:
            digest = _file_hash(path)
        except OSError as e:
            logger.warning("skip_unreadable path=%s err=%s", path, e)
            return
        if digest in seen_hashes:
            stats.duplicates_skipped += 1
            return
        seen_hashes.add(digest)
        dest = output / split / label / f"{digest[:16]}_{path.name}"
        _link_or_copy(path, dest)
        stats.by_split[split][label] += 1
        stats.total_copied += 1
        stats.sources[source] = stats.sources.get(source, 0) + 1

    # 1) chest_xray — preserve original splits
    for split in ("train", "val", "test"):
        for label in ("NORMAL", "PNEUMONIA"):
            src_dir = CHEST_XRAY_DIR / split / label
            for img in _iter_images(src_dir):
                ingest(img, split, label, f"chest_xray/{split}/{label}")

    # Also handle nested chest_xray/chest_xray if present
    nested = CHEST_XRAY_DIR / "chest_xray"
    if nested.is_dir():
        for split in ("train", "val", "test"):
            for label in ("NORMAL", "PNEUMONIA"):
                src_dir = nested / split / label
                for img in _iter_images(src_dir):
                    ingest(img, split, label, f"chest_xray_nested/{split}/{label}")

    # 2) Tuberculosis dataset
    tb_normal_dir, tb_disease_dir = _resolve_tb_dirs()
    tb_normal_splits = _split_tb_paths(_iter_images(tb_normal_dir), seed=seed)
    tb_disease_splits = _split_tb_paths(_iter_images(tb_disease_dir), seed=seed + 1)

    for split, paths in tb_normal_splits.items():
        for img in paths:
            ingest(img, split, "NORMAL", "tuberculosis/Normal")

    for split, paths in tb_disease_splits.items():
        for img in paths:
            ingest(img, split, "TUBERCULOSIS", "tuberculosis/Tuberculosis")

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "output": str(output),
        "classes": list(CLASS_NAMES),
        "by_split": stats.by_split,
        "duplicates_skipped": stats.duplicates_skipped,
        "total_images": stats.total_copied,
        "sources": stats.sources,
        "chest_xray_dir": str(CHEST_XRAY_DIR),
        "tuberculosis_dir": str(TUBERCULOSIS_DIR),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    logger.info("unified_dataset_built total=%s manifest=%s", stats.total_copied, output / "manifest.json")
    return manifest


def validate_unified_dataset(root: Path | None = None) -> dict:
    root = root or UNIFIED_DATASET_DIR
    issues: list[str] = []
    by_split: dict[str, dict[str, int]] = {}

    for split in ("train", "val", "test"):
        by_split[split] = {}
        for label in CLASS_NAMES:
            d = root / split / label
            if not d.is_dir():
                issues.append(f"Missing: {d}")
                by_split[split][label] = 0
            else:
                n = len(_iter_images(d))
                by_split[split][label] = n
                if split == "train" and n == 0:
                    issues.append(f"Empty train class: {label}")

    train_total = sum(by_split.get("train", {}).values())
    return {
        "valid": len(issues) == 0 and train_total >= 30,
        "issues": issues,
        "by_split": by_split,
        "path": str(root),
        "classes": list(CLASS_NAMES),
    }
