from __future__ import annotations

import logging

from sqlalchemy import text

from app.database.db import engine

logger = logging.getLogger("medical_ai.schema")

_AUTH_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        email VARCHAR(255) NOT NULL UNIQUE,
        hashed_password VARCHAR(255) NOT NULL,
        full_name VARCHAR(256) NOT NULL DEFAULT '',
        is_active BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS user_id UUID",
    """
    DO $$ BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint WHERE conname = 'reports_user_id_fkey'
        ) THEN
            ALTER TABLE reports
            ADD CONSTRAINT reports_user_id_fkey
            FOREIGN KEY (user_id) REFERENCES users(id);
        END IF;
    END $$
    """,
]

_PHASE3_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS patients (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        display_name VARCHAR(256) NOT NULL DEFAULT 'Anonymous',
        external_id VARCHAR(128),
        meta JSONB NOT NULL DEFAULT '{}',
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS patient_id UUID",
    """
    DO $$ BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint WHERE conname = 'reports_patient_id_fkey'
        ) THEN
            ALTER TABLE reports
            ADD CONSTRAINT reports_patient_id_fkey
            FOREIGN KEY (patient_id) REFERENCES patients(id);
        END IF;
    END $$
    """,
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS extraction_meta JSONB NOT NULL DEFAULT '{}'",
    """
    CREATE TABLE IF NOT EXISTS document_chunks (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        report_id UUID NOT NULL,
        content TEXT NOT NULL,
        embedding JSONB NOT NULL,
        chunk_index INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_document_chunks_report ON document_chunks(report_id)",
]

_RADIOLOGY_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS radiology_studies (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        user_id UUID,
        filename VARCHAR(512) NOT NULL,
        diagnosis VARCHAR(64) NOT NULL,
        confidence DOUBLE PRECISION NOT NULL,
        ai_result JSONB NOT NULL DEFAULT '{}',
        heatmap_path VARCHAR(1024),
        image_path VARCHAR(1024),
        model_version VARCHAR(128),
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_radiology_studies_user ON radiology_studies(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_radiology_studies_created ON radiology_studies(created_at DESC)",
    """
    DO $$ BEGIN
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint WHERE conname = 'radiology_studies_user_id_fkey'
        ) THEN
            ALTER TABLE radiology_studies
            ADD CONSTRAINT radiology_studies_user_id_fkey
            FOREIGN KEY (user_id) REFERENCES users(id);
        END IF;
    END $$
    """,
]

# Per-user isolation: user_id is mandatory on all owned data. These run last so
# the columns/tables already exist. SET NOT NULL is idempotent; it will fail
# loudly only if orphaned (user_id IS NULL) rows still exist — which is the
# intended guard for a clean, per-user database.
_ENFORCE_STATEMENTS = [
    "ALTER TABLE reports ALTER COLUMN user_id SET NOT NULL",
    "ALTER TABLE radiology_studies ALTER COLUMN user_id SET NOT NULL",
]


def ensure_phase3_schema() -> None:
    """Apply auth + Phase 3 + radiology tables if missing (safe on every startup)."""
    try:
        with engine.begin() as conn:
            for stmt in (
                _AUTH_STATEMENTS
                + _PHASE3_STATEMENTS
                + _RADIOLOGY_STATEMENTS
                + _ENFORCE_STATEMENTS
            ):
                conn.execute(text(stmt))
        logger.info("schema_phase3_ok")
    except Exception as e:
        logger.error("schema_phase3_failed: %s", e)
        raise
