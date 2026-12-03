# syntax=docker/dockerfile:1

# ---- 1. Build the React frontend -------------------------------------------------------------
FROM node:22.22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- 2. Runtime: FastAPI serves the API, uploads and the built frontend -------------------------
FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    # Production defaults. Secrets are NOT set here; pass them at runtime (see deploy/.env.production.example).
    APP_ENV=production \
    COOKIE_SECURE=true \
    # Database and uploads share one volume so a single disk mount persists all content.
    DATABASE_URL=sqlite:////data/portfolio.db \
    UPLOAD_DIR=/data/uploads \
    PORT=8000

WORKDIR /app/backend

COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

# Unprivileged user. Code stays owned by root (read-only for the app); only /data is writable.
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --home-dir /nonexistent --shell /usr/sbin/nologin app \
 && mkdir -p /data/uploads \
 && chown -R app:app /data

COPY backend/ ./
COPY --from=frontend-build /app/frontend/dist /app/frontend/dist
COPY deploy/entrypoint.sh /usr/local/bin/portfolio-entrypoint
RUN chmod 0755 /usr/local/bin/portfolio-entrypoint

USER app
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os, sys, urllib.request; sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/health', timeout=4).status == 200 else 1)"

ENTRYPOINT ["portfolio-entrypoint"]
