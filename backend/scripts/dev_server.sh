#!/usr/bin/env bash
# Dev server: reload only app code, not uploads/data.
set -euo pipefail
cd "$(dirname "$0")/.."
source .venv/bin/activate 2>/dev/null || true

export UPLOAD_DIR="${UPLOAD_DIR:-../data/uploads}"
mkdir -p "$UPLOAD_DIR"

exec uvicorn app.main:app \
  --reload \
  --port "${PORT:-8000}" \
  --reload-dir app \
  --reload-exclude 'uploads' \
  --reload-exclude 'data' \
  --reload-exclude '.venv' \
  --reload-exclude '__pycache__'
