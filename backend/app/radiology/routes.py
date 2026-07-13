from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import desc, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.radiology_study import RadiologyStudy
from app.models.user import User
from app.radiology.service import model_status, process_chest_xray_upload

router = APIRouter(prefix="/radiology", tags=["radiology"])
logger = logging.getLogger("medical_ai.radiology.routes")

ALLOWED_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}


@router.get("/status")
def radiology_status():
    return model_status()


@router.post("/upload")
async def upload_radiology_study(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    filename = file.filename or "xray.png"
    lower = filename.lower()
    if not any(lower.endswith(ext) for ext in ALLOWED_SUFFIXES):
        raise HTTPException(
            status_code=400,
            detail="Supported imaging formats: PNG, JPG, JPEG, WEBP, TIFF.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file.")

    study_id = uuid.uuid4()
    try:
        ai_payload = process_chest_xray_upload(file_bytes, filename, study_id)
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=503,
            detail=str(e),
        ) from e
    except Exception as e:
        logger.exception("radiology_analysis_failed")
        raise HTTPException(status_code=500, detail=f"Radiology analysis failed: {e}") from e

    study = RadiologyStudy(
        id=study_id,
        user_id=user.id,
        filename=filename,
        diagnosis=ai_payload["diagnosis"],
        confidence=ai_payload["confidence"],
        ai_result=ai_payload,
        heatmap_path=ai_payload.get("heatmap_path"),
        image_path=ai_payload.get("image_path"),
        model_version=ai_payload.get("model", {}).get("version"),
    )
    try:
        db.add(study)
        db.commit()
        db.refresh(study)
    except OperationalError as e:
        raise HTTPException(status_code=500, detail="Database error saving study.") from e

    return {
        "success": True,
        "id": str(study.id),
        "created_at": study.created_at.isoformat(),
        "diagnosis": study.diagnosis,
        "confidence": study.confidence,
        "confidence_percent": ai_payload.get("confidence_percent"),
        "report": ai_payload.get("report"),
        "analysis": ai_payload.get("analysis"),
        "heatmap_url": f"/radiology/studies/{study.id}/heatmap",
        "model": ai_payload.get("model"),
    }


@router.get("/studies")
def list_radiology_studies(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Scope strictly to the authenticated user's own studies.
    stmt = (
        select(RadiologyStudy)
        .where(RadiologyStudy.user_id == user.id)
        .order_by(desc(RadiologyStudy.created_at))
        .limit(100)
    )
    rows = db.execute(stmt).scalars().all()
    return [
        {
            "id": str(r.id),
            "filename": r.filename,
            "created_at": r.created_at.isoformat(),
            "diagnosis": r.diagnosis,
            "confidence": r.confidence,
            "confidence_percent": round(r.confidence * 100, 1),
            "technical_quality": (r.ai_result or {})
            .get("analysis", {})
            .get("technical_quality"),
            "heatmap_url": f"/radiology/studies/{r.id}/heatmap",
        }
        for r in rows
    ]


@router.get("/studies/{study_id}")
def get_radiology_study(
    study_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    study = db.get(RadiologyStudy, study_id)
    if not study or study.user_id != user.id:
        raise HTTPException(status_code=404, detail="Study not found.")
    return {
        "id": str(study.id),
        "filename": study.filename,
        "created_at": study.created_at.isoformat(),
        "diagnosis": study.diagnosis,
        "confidence": study.confidence,
        "confidence_percent": round(study.confidence * 100, 1),
        "ai_result": study.ai_result,
        "report": (study.ai_result or {}).get("report"),
        "analysis": (study.ai_result or {}).get("analysis"),
        "heatmap_url": f"/radiology/studies/{study.id}/heatmap",
        "model_version": study.model_version,
    }


@router.get("/studies/{study_id}/heatmap")
def get_study_heatmap(
    study_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    study = db.get(RadiologyStudy, study_id)
    if not study or study.user_id != user.id or not study.heatmap_path:
        raise HTTPException(status_code=404, detail="Heatmap not found.")
    path = Path(study.heatmap_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Heatmap file missing.")
    return FileResponse(path, media_type="image/png")
