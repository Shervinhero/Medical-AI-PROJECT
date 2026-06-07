from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.ai.vector_store import index_report
from app.core.deps import get_optional_user
from app.database.session import get_db
from app.models.report import Report
from app.models.user import User
from app.nlp.engine import interpret_labs
from app.ocr.document_extractor import extract_document_text

ALLOWED_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}


router = APIRouter()
logger = logging.getLogger("medical_ai.upload")


def _default_upload_dir() -> Path:
    """Store uploads outside backend/ so uvicorn --reload does not restart mid-upload."""
    backend_root = Path(__file__).resolve().parents[2]
    return backend_root.parent / "data" / "uploads"


UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(_default_upload_dir()))).resolve()
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/upload-report")
async def upload_report(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    filename = file.filename or "upload.pdf"
    lower = filename.lower()
    if not any(lower.endswith(ext) for ext in ALLOWED_SUFFIXES):
        raise HTTPException(
            status_code=400,
            detail="Supported formats: PDF, PNG, JPG, JPEG, WEBP, TIFF.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file.")

    try:
        extracted_text, extraction_meta = extract_document_text(filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    extraction_meta["language_support"] = ["en", "de"]
    ai_result = interpret_labs(filename=filename, extracted_text=extracted_text)
    ai_result["extraction_meta"] = extraction_meta

    report = Report(
        filename=filename,
        extracted_text=extracted_text,
        ai_result=ai_result,
        extraction_meta=extraction_meta,
        user_id=user.id if user else None,
    )
    safe_name = f"{datetime.utcnow().strftime('%Y%m%dT%H%M%S')}_{filename}"
    out_path = UPLOAD_DIR / safe_name

    try:
        db.add(report)
        db.commit()
        db.refresh(report)
        try:
            index_report(db, report.id, extracted_text)
        except Exception as idx_err:
            logger.warning("index_report_failed report_id=%s err=%s", report.id, idx_err)

        # Write file after analysis so dev reload watchers are not triggered mid-request.
        try:
            out_path.write_bytes(file_bytes)
            extraction_meta["stored_path"] = str(out_path)
        except OSError as file_err:
            logger.warning("upload_file_save_failed path=%s err=%s", out_path, file_err)
    except OperationalError as e:
        # Return a clear actionable error instead of a generic 500.
        raise HTTPException(
            status_code=500,
            detail=(
                "Database connection failed. If you are using docker-compose Postgres, run "
                "`docker compose up -d` from the repo root. Otherwise set `DATABASE_URL` in backend/.env "
                "to match your local Postgres user/database."
            ),
        ) from e

    summary = ai_result.get("summary") or {}
    return {
        "success": True,
        "id": str(report.id),
        "created_at": report.created_at.isoformat(),
        "markers_detected": summary.get("markers_detected", len(ai_result.get("findings", []))),
        **ai_result,
    }

