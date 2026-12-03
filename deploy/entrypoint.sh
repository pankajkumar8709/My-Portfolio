#!/bin/sh
# Container start: migrate the database, create the admin user on first boot, then run one uvicorn worker.
# One worker is intentional: rate limits and the GitHub/LeetCode sync schedule live in process memory,
# and SQLite handles a single writer best. That is plenty for a portfolio.
set -eu

mkdir -p /data/uploads

alembic upgrade head
python -m app.seed.seed_data

# FORWARDED_ALLOW_IPS: addresses of the reverse proxy allowed to set X-Forwarded-For / -Proto.
# docker-compose sets it to the Caddy network; PaaS hosts usually need "*" (their router is the only way in).
exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --workers 1 \
  --proxy-headers \
  --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-127.0.0.1}" \
  --no-server-header \
  --log-level "${LOG_LEVEL:-info}"
