from __future__ import annotations

import logging
import re
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.embeddings import cosine_similarity, embed_text, embed_texts
from app.models.patient import DocumentChunk

logger = logging.getLogger("medical_ai.vector_store")

CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


def chunk_text(text: str) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    if not paragraphs:
        paragraphs = [ln.strip() for ln in text.splitlines() if ln.strip()]

    chunks: list[str] = []
    buffer = ""

    for para in paragraphs:
        if len(buffer) + len(para) < CHUNK_SIZE:
            buffer = f"{buffer}\n{para}".strip()
        else:
            if buffer:
                chunks.append(buffer)
            buffer = para

        while len(buffer) > CHUNK_SIZE:
            chunks.append(buffer[:CHUNK_SIZE])
            buffer = buffer[CHUNK_SIZE - CHUNK_OVERLAP :]

    if buffer:
        chunks.append(buffer)

    return chunks or [text[:CHUNK_SIZE]] if text else []


def index_report(db: Session, report_id: uuid.UUID, text: str) -> int:
    """Chunk report text, embed, and store for RAG."""
    db.execute(delete(DocumentChunk).where(DocumentChunk.report_id == report_id))

    pieces = chunk_text(text)
    if not pieces:
        return 0

    embeddings = embed_texts(pieces)
    for i, (content, emb) in enumerate(zip(pieces, embeddings, strict=True)):
        db.add(
            DocumentChunk(
                report_id=report_id,
                content=content,
                embedding=emb,
                chunk_index=i,
            )
        )
    db.commit()
    logger.info("indexed_report report_id=%s chunks=%s", report_id, len(pieces))
    return len(pieces)


def search(
    db: Session,
    query: str,
    report_id: uuid.UUID | None = None,
    top_k: int = 5,
) -> list[dict]:
    q_emb = embed_text(query)
    stmt = select(DocumentChunk)
    if report_id:
        stmt = stmt.where(DocumentChunk.report_id == report_id)

    rows = db.execute(stmt).scalars().all()
    scored: list[tuple[float, DocumentChunk]] = []
    for row in rows:
        score = cosine_similarity(q_emb, row.embedding)
        scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "content": row.content,
            "score": round(score, 4),
            "report_id": str(row.report_id),
            "chunk_index": row.chunk_index,
        }
        for score, row in scored[:top_k]
        if score > 0.1
    ]
