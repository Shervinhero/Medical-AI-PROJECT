from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.report import Report
from app.models.user import User


router = APIRouter()


@router.get("/reports")
def list_reports(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Scope strictly to the authenticated user's own reports.
    stmt = (
        select(Report)
        .where(Report.user_id == user.id)
        .order_by(desc(Report.created_at))
        .limit(200)
    )
    items = db.execute(stmt).scalars().all()
    return [
        {
            "id": str(r.id),
            "filename": r.filename,
            "created_at": r.created_at.isoformat(),
            "patient_id": str(r.patient_id) if r.patient_id else None,
            "extraction_meta": r.extraction_meta or {},
            "ai_result": r.ai_result,
        }
        for r in items
    ]

