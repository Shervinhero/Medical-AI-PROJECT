from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag import build_clinical_context, generate_response_stream
from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.report import Report
from app.models.user import User

router = APIRouter()


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    report_id: str | None = None
    history: list[ChatMessage] = Field(default_factory=list)


@router.post("/chat")
async def chat(
    req: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Non-streaming chat (full response)."""
    tokens = list(_prepare_stream(db, req, user))
    return {"response": "".join(tokens)}


@router.post("/chat/stream")
async def chat_stream(
    req: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """SSE streaming clinical AI assistant."""

    def event_generator():
        try:
            for token in _prepare_stream(db, req, user):
                yield f"data: {json.dumps({'token': token})}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _prepare_stream(db: Session, req: ChatRequest, user: User):
    ai_result = None
    if req.report_id:
        try:
            rid = uuid.UUID(req.report_id)
        except ValueError as e:
            raise HTTPException(status_code=400, detail="Invalid report_id") from e

        # Scope the report lookup to the authenticated user so no one can
        # chat over another user's report by guessing its id.
        report = db.execute(
            select(Report).where(Report.id == rid, Report.user_id == user.id)
        ).scalar_one_or_none()
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        ai_result = report.ai_result

    context = build_clinical_context(db, req.message, req.report_id, ai_result)
    history = [{"role": m.role, "content": m.content} for m in req.history]

    yield from generate_response_stream(req.message, context, history)
