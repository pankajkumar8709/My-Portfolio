#!/bin/sh
# Render start command (native Python runtime, free plan).
# The free plan has no persistent disk: all content lives in Supabase (Postgres + Storage).
set -eu

# Create or update the tables in Supabase, then create the admin user if the database has none.
alembic upgrade head
python -m app.seed.seed_data

# One worker: rate limits and the activity-sync check live in memory, and 512 MB RAM is the free limit.
# Render's load balancer is the only way in, so its forwarded headers can be trusted.
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-10000}" \
  --workers 1 \
  --proxy-headers \
  --forwarded-allow-ips "*" \
  --no-server-header
