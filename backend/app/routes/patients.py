from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.patient import Patient
from app.models.report import Report

router = APIRouter()


class PatientCreate(BaseModel):
    display_name: str = "Anonymous"
    external_id: str | None = None


@router.post("/patients")
def create_patient(body: PatientCreate, db: Session = Depends(get_db)):
    p = Patient(display_name=body.display_name, external_id=body.external_id)
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": str(p.id), "display_name": p.display_name}


@router.get("/patients/{patient_id}/reports")
def patient_reports(patient_id: str, db: Session = Depends(get_db)):
    pid = uuid.UUID(patient_id)
    stmt = (
        select(Report)
        .where(Report.patient_id == pid)
        .order_by(desc(Report.created_at))
        .limit(50)
    )
    items = db.execute(stmt).scalars().all()
    return [
        {
            "id": str(r.id),
            "filename": r.filename,
            "created_at": r.created_at.isoformat(),
            "summary": r.ai_result.get("summary"),
        }
        for r in items
    ]
