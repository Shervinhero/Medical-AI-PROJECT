from __future__ import annotations

import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent

# Dataset
DATASET_ROOT = Path(os.getenv("RADIOLOGY_DATASET_ROOT", REPO_ROOT / "datasetMR"))
CHEST_XRAY_DIR = DATASET_ROOT / "chest_xray"
TUBERCULOSIS_DIR = DATASET_ROOT / "tuberculosis"
UNIFIED_DATASET_DIR = DATASET_ROOT / "unified_dataset"
INCOMING_DIR = DATASET_ROOT / "incoming"
APPROVED_DIR = DATASET_ROOT / "approved"
VERSIONS_DIR = DATASET_ROOT / "versions"

# 3-class radiology taxonomy
CLASS_NAMES = ("NORMAL", "PNEUMONIA", "TUBERCULOSIS")
CLASS_TO_IDX = {c: i for i, c in enumerate(CLASS_NAMES)}

# Training data source (unified after build)
TRAIN_DATA_DIR = Path(os.getenv("RADIOLOGY_TRAIN_DATA", UNIFIED_DATASET_DIR))

# Split ratios for tuberculosis-only images (chest_xray keeps original splits)
TB_TRAIN_RATIO = float(os.getenv("TB_TRAIN_RATIO", "0.70"))
TB_VAL_RATIO = float(os.getenv("TB_VAL_RATIO", "0.15"))

# Training
ARCHITECTURES = ("resnet50", "densenet121", "efficientnet_b0")
IMAGE_SIZE = int(os.getenv("RADIOLOGY_IMAGE_SIZE", "224"))
BATCH_SIZE = int(os.getenv("RADIOLOGY_BATCH_SIZE", "32"))
NUM_EPOCHS = int(os.getenv("RADIOLOGY_EPOCHS", "12"))
LEARNING_RATE = float(os.getenv("RADIOLOGY_LR", "1e-4"))
EARLY_STOPPING_PATIENCE = int(os.getenv("RADIOLOGY_EARLY_STOP", "4"))
NUM_WORKERS = int(os.getenv("RADIOLOGY_NUM_WORKERS", "0"))

# Artifacts
MODEL_DIR = Path(os.getenv("RADIOLOGY_MODEL_DIR", BACKEND_ROOT / "models" / "radiology"))
BEST_CHECKPOINT = MODEL_DIR / "best.pt"
BEST_METADATA = MODEL_DIR / "metadata.json"
RUNS_DIR = MODEL_DIR / "runs"
EVALUATION_REPORT = MODEL_DIR / "evaluation_report.json"
CONFUSION_MATRIX_IMAGE = MODEL_DIR / "confusion_matrix.png"

# Runtime uploads
RADIOLOGY_UPLOAD_DIR = Path(
    os.getenv("RADIOLOGY_UPLOAD_DIR", REPO_ROOT / "data" / "radiology")
)

CONFIDENCE_THRESHOLD = float(os.getenv("RADIOLOGY_CONFIDENCE_THRESHOLD", "0.5"))
