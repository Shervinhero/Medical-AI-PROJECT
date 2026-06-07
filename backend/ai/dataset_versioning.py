from __future__ import annotations

import json
import logging
import os
import random
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from ai.config import (
    CHEST_XRAY_DIR,
    CLASS_NAMES,
    DATASET_ROOT,
    TB_TRAIN_RATIO,
    TB_VAL_RATIO,
    TUBERCULOSIS_DIR,
    UNIFIED_DATASET_DIR,
    VERSIONS_DIR,
)
from ai.perceptual_hash import compute_phash, is_duplicate
from ai.shenzhen_loader import load_shenzhen_records
from ai.unified_dataset import (
    IMAGE_SUFFIXES,
    _iter_images,
    _link_or_copy,
    _resolve_tb_dirs,
    _split_tb_paths,
)

logger = logging.getLogger("medical_ai.radiology.dataset_versioning")


def count_by_class(root: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for split in ("train", "val", "test"):
        out[split] = {}
        for label in CLASS_NAMES:
            d = root / split / label
            out[split][label] = len(_iter_images(d)) if d.is_dir() else 0
    return out


def totals(by_split: dict[str, dict[str, int]]) -> dict[str, int]:
    t = {c: 0 for c in CLASS_NAMES}
    for split in by_split.values():
        for c in CLASS_NAMES:
            t[c] += split.get(c, 0)
    return t


@dataclass
class MergeResult:
    version_id: str
    version_dir: Path
    data_dir: Path
    before_totals: dict[str, int]
    after_totals: dict[str, int]
    shenzhen_added: dict[str, int]
    phash_duplicates_skipped: int
    sources: dict[str, int] = field(default_factory=dict)


def build_dataset_version(
    version_id: str,
    *,
    include_shenzhen: bool = True,
    clean: bool = True,
    seed: int = 42,
) -> MergeResult:
    """
    Build a versioned dataset under datasetMR/versions/{version_id}/data/
    without modifying chest_xray, unified_dataset, or source TB folders.
    """
    version_dir = VERSIONS_DIR / version_id
    data_dir = version_dir / "data"

    # Before stats from existing unified_dataset (read-only)
    before_manifest = {}
    um = UNIFIED_DATASET_DIR / "manifest.json"
    if um.is_file():
        before_manifest = json.loads(um.read_text())
    before_by = before_manifest.get("by_split", count_by_class(UNIFIED_DATASET_DIR))
    before_totals = totals(before_by)

    if clean and data_dir.exists():
        shutil.rmtree(data_dir)
    for split in ("train", "val", "test"):
        for label in CLASS_NAMES:
            (data_dir / split / label).mkdir(parents=True, exist_ok=True)

    phash_index: dict[str, str] = {}
    stats_sources: dict[str, int] = {}
    phash_dup = 0
    shenzhen_added = {c: 0 for c in CLASS_NAMES}

    def ingest(path: Path, split: str, label: str, source: str) -> bool:
        nonlocal phash_dup
        try:
            ph = compute_phash(path)
        except Exception as e:
            logger.warning("phash_failed path=%s err=%s", path, e)
            return False
        if is_duplicate(ph, phash_index, threshold=0):
            phash_dup += 1
            return False
        phash_index[ph] = source
        dest = data_dir / split / label / f"{ph}_{path.name}"
        _link_or_copy(path, dest)
        stats_sources[source] = stats_sources.get(source, 0) + 1
        return True

    # chest_xray — preserve splits
    for split in ("train", "val", "test"):
        for label in ("NORMAL", "PNEUMONIA"):
            for img in _iter_images(CHEST_XRAY_DIR / split / label):
                ingest(img, split, label, f"chest_xray/{split}/{label}")
        nested = CHEST_XRAY_DIR / "chest_xray"
        if nested.is_dir():
            for split in ("train", "val", "test"):
                for label in ("NORMAL", "PNEUMONIA"):
                    for img in _iter_images(nested / split / label):
                        ingest(img, split, label, f"chest_xray_nested/{split}/{label}")

    # Legacy tuberculosis folder
    try:
        tb_normal_dir, tb_disease_dir = _resolve_tb_dirs()
        for split, paths in _split_tb_paths(_iter_images(tb_normal_dir), seed=seed).items():
            for img in paths:
                ingest(img, split, "NORMAL", "tuberculosis/Normal")
        for split, paths in _split_tb_paths(_iter_images(tb_disease_dir), seed=seed + 1).items():
            for img in paths:
                ingest(img, split, "TUBERCULOSIS", "tuberculosis/Tuberculosis")
    except FileNotFoundError:
        logger.warning("tuberculosis_folder_missing skip")

    # Shenzhen
    if include_shenzhen:
        records = load_shenzhen_records()
        by_label: dict[str, list] = {c: [] for c in CLASS_NAMES}
        for r in records:
            by_label.setdefault(r.label, []).append(r)
        rng = random.Random(seed + 99)
        for label, recs in by_label.items():
            paths = [r.path for r in recs]
            splits = _split_tb_paths(paths, seed=seed + (1 if label == "TUBERCULOSIS" else 2))
            for split, plist in splits.items():
                for p in plist:
                    if ingest(p, split, label, f"shenzhen/{label}"):
                        shenzhen_added[label] += 1

    after_by = count_by_class(data_dir)
    after_totals = totals(after_by)

    manifest = {
        "version_id": version_id,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "data_dir": str(data_dir),
        "classes": list(CLASS_NAMES),
        "include_shenzhen": include_shenzhen,
        "deduplication": "perceptual_hash_phash",
        "before_totals": before_totals,
        "after_totals": after_totals,
        "by_split": after_by,
        "shenzhen_added": shenzhen_added,
        "phash_duplicates_skipped": phash_dup,
        "sources": stats_sources,
        "baseline_reference": str(UNIFIED_DATASET_DIR),
    }
    (version_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (version_dir / "merge_report.json").write_text(
        json.dumps(
            {
                "before": before_totals,
                "after": after_totals,
                "delta": {c: after_totals[c] - before_totals.get(c, 0) for c in CLASS_NAMES},
                "shenzhen_added": shenzhen_added,
                "phash_duplicates_skipped": phash_dup,
            },
            indent=2,
        )
    )

    logger.info("version_built id=%s after=%s", version_id, after_totals)
    return MergeResult(
        version_id=version_id,
        version_dir=version_dir,
        data_dir=data_dir,
        before_totals=before_totals,
        after_totals=after_totals,
        shenzhen_added=shenzhen_added,
        phash_duplicates_skipped=phash_dup,
        sources=stats_sources,
    )
