from __future__ import annotations

from app.database.db import engine
from app.models.patient import DocumentChunk, Patient  # noqa: F401
from app.models.report import Base, Report  # noqa: F401


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Tables created (reports, patients, document_chunks).")


if __name__ == "__main__":
    main()
