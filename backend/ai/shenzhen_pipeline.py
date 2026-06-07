"""
Merge Shenzhen TB dataset into a versioned radiology dataset, retrain, evaluate,
and conditionally update production best.pt.
"""
from __future__ import annotations

import json
import logging
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from ai.class_weights import compute_class_weights
from ai.config import (
    ARCHITECTURES,
    BATCH_SIZE,
    BEST_CHECKPOINT,
    BEST_METADATA,
    CLASS_NAMES,
    EVALUATION_REPORT,
    IMAGE_SIZE,
    MODEL_DIR,
    NUM_EPOCHS,
    NUM_WORKERS,
    RUNS_DIR,
    UNIFIED_DATASET_DIR,
    VERSIONS_DIR,
)
from ai.dataset_versioning import build_dataset_version, count_by_class, totals
from ai.evaluation import evaluate_model
from ai.model import build_model, get_device, load_checkpoint
from ai.train import train_architecture, _dataloaders as train_dataloaders
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("medical_ai.radiology.shenzhen_pipeline")

REPO_ROOT = BACKEND.parent
FINAL_REPORT = REPO_ROOT / "docs" / "RADIOLOGY_SHENZHEN_MERGE_REPORT.md"


def _load_baseline_test_metrics() -> dict:
    if EVALUATION_REPORT.is_file():
        return json.loads(EVALUATION_REPORT.read_text()).get("test_metrics", {})
    if BEST_METADATA.is_file():
        return json.loads(BEST_METADATA.read_text()).get("test_metrics", {})
    return {}


def _tb_metrics(metrics: dict) -> dict:
    pc = (metrics or {}).get("per_class", {})
    return pc.get("TUBERCULOSIS", {})


def _should_replace_production(baseline: dict, candidate: dict) -> bool:
    """Replace best.pt only if overall TEST performance improves."""
    b_acc = float(baseline.get("accuracy") or 0)
    c_acc = float(candidate.get("accuracy") or 0)
    if c_acc > b_acc:
        return True
    if c_acc < b_acc:
        return False
    b_f1 = float(baseline.get("macro_f1") or 0)
    c_f1 = float(candidate.get("macro_f1") or 0)
    return c_f1 > b_f1


def run_pipeline(version_id: str | None = None, *, skip_dataset_build: bool = False) -> dict:
    VERSIONS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    version_id = version_id or f"v2_shenzhen_{ts}"

    # Baseline snapshot (reference only — does not copy chest_xray)
    baseline_ref = VERSIONS_DIR / "v1_baseline_unified"
    baseline_ref.mkdir(parents=True, exist_ok=True)
    um = UNIFIED_DATASET_DIR / "manifest.json"
    if um.is_file():
        shutil.copy2(um, baseline_ref / "manifest.json")
    (baseline_ref / "README.txt").write_text(
        "Read-only reference to datasetMR/unified_dataset (pre-Shenzhen production build).\n"
        f"Source: {UNIFIED_DATASET_DIR}\n"
    )

    baseline_test = _load_baseline_test_metrics()
    baseline_tb = _tb_metrics(baseline_test)

    version_dir = VERSIONS_DIR / version_id
    manifest_path = version_dir / "manifest.json"
    if skip_dataset_build and manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text())
        data_dir = Path(manifest["data_dir"])
        merge = type(
            "MergeResult",
            (),
            {
                "version_id": version_id,
                "version_dir": version_dir,
                "data_dir": data_dir,
                "before_totals": manifest.get("before_totals", {}),
                "after_totals": manifest.get("after_totals", {}),
                "shenzhen_added": manifest.get("shenzhen_added", {}),
                "phash_duplicates_skipped": manifest.get("phash_duplicates_skipped", 0),
            },
        )()
        logger.info("Skipping dataset build; using existing %s", data_dir)
    else:
        logger.info("Building versioned dataset %s ...", version_id)
        merge = build_dataset_version(version_id, include_shenzhen=True, clean=True)
        data_dir = merge.data_dir

    validation = {
        "valid": True,
        "issues": [],
        "by_split": count_by_class(data_dir),
        "version_id": version_id,
        "data_dir": str(data_dir),
    }
    for split in ("train", "val", "test"):
        for label in CLASS_NAMES:
            if not (data_dir / split / label).is_dir():
                validation["valid"] = False
                validation["issues"].append(f"missing {split}/{label}")

    train_loader, val_loader, test_loader = train_dataloaders(IMAGE_SIZE, data_dir=data_dir)
    device = get_device()
    class_weights = compute_class_weights(train_loader.dataset, len(CLASS_NAMES))
    logger.info("class_weights=%s", class_weights.tolist())

    comparison: list[dict] = []
    for arch in ARCHITECTURES:
        logger.info("=== Training %s on %s ===", arch, version_id)
        result = train_architecture(arch, train_loader, val_loader, class_weights, device)
        if result.get("checkpoint"):
            model, _ = load_checkpoint(result["checkpoint"], device)
            test_metrics = evaluate_model(model, test_loader, device, CLASS_NAMES)
            result["test_metrics"] = test_metrics
        comparison.append(result)

    trained = [r for r in comparison if r.get("checkpoint")]
    if not trained:
        raise RuntimeError("No architecture trained successfully")

    best = max(trained, key=lambda r: r["best_val_accuracy"])
    new_test = best.get("test_metrics") or {}
    new_tb = _tb_metrics(new_test)
    replace = _should_replace_production(baseline_test, new_test)

    report = {
        "pipeline_at": datetime.now(timezone.utc).isoformat(),
        "version_id": version_id,
        "data_dir": str(data_dir),
        "before_totals": merge.before_totals,
        "after_totals": merge.after_totals,
        "shenzhen_added": merge.shenzhen_added,
        "phash_duplicates_skipped": merge.phash_duplicates_skipped,
        "baseline_test_metrics": baseline_test,
        "new_test_metrics": new_test,
        "tuberculosis_before": baseline_tb,
        "tuberculosis_after": new_tb,
        "production_replaced": replace,
        "selected_architecture": best["architecture"],
        "comparison": comparison,
    }

    version_dir = merge.version_dir
    (version_dir / "pipeline_report.json").write_text(json.dumps(report, indent=2, default=str))

    if replace and best.get("checkpoint"):
        backup = BEST_CHECKPOINT.with_suffix(".pt.pre_shenzhen")
        if BEST_CHECKPOINT.is_file() and not backup.is_file():
            shutil.copy2(BEST_CHECKPOINT, backup)
        shutil.copy2(best["checkpoint"], BEST_CHECKPOINT)
        logger.info("Production model updated → %s", BEST_CHECKPOINT)
    else:
        logger.info(
            "Keeping existing best.pt (test acc %.4f → %.4f, macro_f1 %.4f → %.4f)",
            baseline_test.get("accuracy", 0),
            new_test.get("accuracy", 0),
            baseline_test.get("macro_f1", 0),
            new_test.get("macro_f1", 0),
        )

    metadata = {
        "version": version_id,
        "built_at": report["pipeline_at"],
        "architecture": best["architecture"],
        "image_size": IMAGE_SIZE,
        "num_classes": len(CLASS_NAMES),
        "class_names": list(CLASS_NAMES),
        "class_weighting": "weighted_cross_entropy",
        "class_weights": class_weights.tolist(),
        "best_val_accuracy": best["best_val_accuracy"],
        "test_metrics": new_test,
        "dataset_version": str(data_dir),
        "shenzhen_merge": {
            "shenzhen_added": merge.shenzhen_added,
            "phash_duplicates_skipped": merge.phash_duplicates_skipped,
            "before_totals": merge.before_totals,
            "after_totals": merge.after_totals,
        },
        "tuberculosis_comparison": {
            "before": baseline_tb,
            "after": new_tb,
        },
        "production_replaced": replace,
        "comparison": [
            {
                "architecture": r["architecture"],
                "val_accuracy": r["best_val_accuracy"],
                "test_accuracy": (r.get("test_metrics") or {}).get("accuracy"),
                "test_macro_f1": (r.get("test_metrics") or {}).get("macro_f1"),
                "tb_f1": _tb_metrics(r.get("test_metrics") or {}).get("f1"),
            }
            for r in comparison
        ],
    }
    BEST_METADATA.write_text(json.dumps(metadata, indent=2))

    from ai.run_evaluation import run_full_evaluation

    import os

    os.environ["RADIOLOGY_TRAIN_DATA"] = str(data_dir)
    from ai import config as ai_config

    ai_config.TRAIN_DATA_DIR = data_dir
    eval_out = run_full_evaluation()
    report["evaluation_report"] = eval_out

    _write_markdown_report(report, merge)
    return report


def _write_markdown_report(report: dict, merge) -> None:
    b = report["before_totals"]
    a = report["after_totals"]
    sa = report["shenzhen_added"]
    tb_b = report["tuberculosis_before"]
    tb_a = report["tuberculosis_after"]
    replaced = report["production_replaced"]
    arch = report["selected_architecture"]

    lines = [
        "# Radiology Shenzhen TB Merge Report",
        "",
        f"Generated: {report['pipeline_at']}",
        "",
        "## Dataset statistics",
        "",
        "| Class | Before | After | Delta |",
        "|-------|--------|-------|-------|",
    ]
    for c in CLASS_NAMES:
        lines.append(f"| {c} | {b.get(c, 0)} | {a.get(c, 0)} | {a.get(c, 0) - b.get(c, 0)} |")

    lines.extend(
        [
            "",
            "## Shenzhen integration",
            "",
            f"- **TB images added (net, after phash):** {sa.get('TUBERCULOSIS', 0)}",
            f"- **NORMAL images added:** {sa.get('NORMAL', 0)}",
            f"- **PNEUMONIA images added:** {sa.get('PNEUMONIA', 0)}",
            f"- **Perceptual-hash duplicates removed:** {report['phash_duplicates_skipped']}",
            f"- **Version directory:** `{report['version_id']}`",
            "",
            "## TUBERCULOSIS detection (TEST set)",
            "",
            "| Metric | Before (pre-Shenzhen model) | After (retrained) |",
            "|--------|---------------------------|-------------------|",
            f"| Precision | {tb_b.get('precision', 'n/a')} | {tb_a.get('precision', 'n/a')} |",
            f"| Recall | {tb_b.get('recall', 'n/a')} | {tb_a.get('recall', 'n/a')} |",
            f"| F1 | {tb_b.get('f1', 'n/a')} | {tb_a.get('f1', 'n/a')} |",
            f"| Support | {tb_b.get('support', 'n/a')} | {tb_a.get('support', 'n/a')} |",
            "",
            f"TB detection **{'improved' if (tb_a.get('f1') or 0) >= (tb_b.get('f1') or 0) else 'did not improve'}** on the new held-out TEST split.",
            "",
            "## Production model",
            "",
            f"- **Best architecture (val accuracy):** {arch}",
            f"- **`best.pt` replaced:** {'Yes' if replaced else 'No (TEST metrics did not beat baseline)'}",
            "",
            "Artifacts: `backend/models/radiology/best.pt`, `metadata.json`, `evaluation_report.json`",
        ]
    )
    FINAL_REPORT.parent.mkdir(parents=True, exist_ok=True)
    FINAL_REPORT.write_text("\n".join(lines) + "\n")
    logger.info("Wrote %s", FINAL_REPORT)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Shenzhen TB merge + retrain pipeline")
    p.add_argument("--version-id", default=None)
    p.add_argument(
        "--skip-dataset-build",
        action="store_true",
        help="Reuse existing version manifest/data if present",
    )
    args = p.parse_args()
    run_pipeline(version_id=args.version_id, skip_dataset_build=args.skip_dataset_build)
