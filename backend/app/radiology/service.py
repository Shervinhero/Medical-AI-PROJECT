from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID

_BACKEND = Path(__file__).resolve().parents[2]
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

logger = logging.getLogger("medical_ai.radiology.service")


def _ai():
    """Lazy import so lab-only installs still start the API."""
    from ai.config import RADIOLOGY_UPLOAD_DIR
    from ai.predict import analyze_chest_xray, get_model_info, _checkpoint_available

    return RADIOLOGY_UPLOAD_DIR, analyze_chest_xray, get_model_info, _checkpoint_available


def process_chest_xray_upload(
    file_bytes: bytes,
    filename: str,
    study_id: UUID,
) -> dict:
    upload_dir, analyze_chest_xray, _, _ = _ai()
    upload_dir.mkdir(parents=True, exist_ok=True)

    study_dir = upload_dir / str(study_id)
    study_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{datetime.utcnow().strftime('%Y%m%dT%H%M%S')}_{filename}"
    image_path = study_dir / safe_name
    image_path.write_bytes(file_bytes)

    heatmap_path = study_dir / "heatmap.png"
    result = analyze_chest_xray(image_path, heatmap_output=heatmap_path)

    return {
        **result,
        "image_path": str(image_path),
        "heatmap_path": result.get("heatmap_path") or str(heatmap_path),
        "filename": filename,
    }


def model_status() -> dict:
    try:
        _, _, get_model_info, checkpoint_available = _ai()
        info = get_model_info()
        return {"model_loaded": checkpoint_available(), "metadata": info}
    except ImportError as e:
        return {
            "model_loaded": False,
            "metadata": {"error": str(e), "hint": "pip install -r requirements-radiology.txt"},
        }
