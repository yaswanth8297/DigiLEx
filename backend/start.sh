#!/bin/sh
set -eu

echo "Running Alembic migrations..."
alembic upgrade head

echo "Ensuring curated content is seeded..."
python scripts/seed_content.py --if-empty

echo "Starting DigiLEx API on port ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
