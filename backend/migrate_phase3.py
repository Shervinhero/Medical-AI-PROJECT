"""
One-time migration helper for existing databases.
Run: python migrate_phase3.py
"""
from __future__ import annotations

from app.database.schema import ensure_phase3_schema


def main() -> None:
    ensure_phase3_schema()
    print("Phase 3 migration complete.")


if __name__ == "__main__":
    main()
