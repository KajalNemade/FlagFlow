#!/bin/bash
set -e

echo "Waiting for PostgreSQL..."
until pg_isready -h "${PGHOST:-postgres}" -U "${POSTGRES_USER:-flagflow}" -d "${POSTGRES_DB:-flagflow}" 2>/dev/null; do
  sleep 2
done
echo "PostgreSQL ready"

echo "Waiting for Redis..."
until redis-cli -h redis -a "${REDIS_PASSWORD:-flagflow_redis_password}" ping 2>/dev/null | grep -q PONG; do
  sleep 2
done
echo "Redis ready"

echo "Running database migrations..."
cd /app
PYTHONPATH=/app alembic upgrade head
echo "Migrations complete"

echo "Seeding demo data..."
PYTHONPATH=/app python -m app.seed 2>&1 | head -20 || echo "(seed skipped - already seeded or error)"

echo "Starting FlagFlow API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level info
