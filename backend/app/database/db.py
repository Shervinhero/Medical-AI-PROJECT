from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


def get_database_url() -> str:
    """
    Production note:
    - Use a secret manager for DATABASE_URL.
    - Prefer SSL and least-privilege DB users.
    """
    # Prefer explicit DATABASE_URL. If not set, default to docker-compose local Postgres.
    # If your local Postgres does not have a "postgres" role, set DATABASE_URL accordingly.
    return os.getenv("DATABASE_URL") or "postgresql+psycopg2://postgres:postgres@localhost:5432/medical_ai"


def create_db_engine() -> Engine:
    url = get_database_url()
    # pool_pre_ping keeps long-lived connections healthy in prod.
    return create_engine(url, pool_pre_ping=True, future=True)


engine = create_db_engine()

