# Pankaj Kumar Mahto — Portfolio

A dark, responsive portfolio with a FastAPI and SQLite backend and a React 18 + TypeScript frontend. Development uses one origin: FastAPI on port 8000, Vite on port 5173, with Vite proxying `/api` and `/uploads` to FastAPI.

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
python -m app.seed.seed_data
uvicorn app.main:app --reload --port 8000
```

The example `.env` is only for local development. Production settings are described under [Deployment](#deployment). SQLite foreign keys and WAL are enabled for each connection. Rate limits are in memory and reset when the server restarts.

Activity comes only from GitHub and LeetCode. Set `GITHUB_USERNAME`, `GITHUB_TOKEN` (needed for the contribution calendar) and `LEETCODE_USERNAME` in `.env`. They sync every `GITHUB_SYNC_HOURS` hours (0 disables the schedule), and the admin Integrations page shows status and a Sync now button. The first GitHub sync backfills history back to account creation. LeetCode uses an unofficial endpoint and counts all submissions, not only accepted ones.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

## Checks

```bash
# Backend (from backend/)
ruff check .
python -m pytest

# Frontend (from frontend/)
npx tsc --noEmit
npm run lint
npm run build

# Dependency vulnerabilities
pip-audit -r backend/requirements.txt
npm audit --prefix frontend
```

Build the frontend and run FastAPI from `backend/` to serve the built `frontend/dist` files and `/api` on one origin.

## Deployment

The `Dockerfile` builds one image: FastAPI serves the API, the uploads and the built frontend. All content (the SQLite database and uploaded files) lives in one volume mounted at `/data`. The image contains no secrets or data; `.dockerignore` keeps `.env`, databases, uploads and `node_modules` out of it.

The container runs as an unprivileged user, applies database migrations on every start, creates the admin user on the first start, and runs a single uvicorn worker. Keep it at one instance and one worker: rate limits and the sync schedule live in process memory, and SQLite expects a single writer.

### Production settings

Copy `deploy/.env.production.example` to `deploy/.env.production` and fill it in. The app refuses to start in production unless:

| Setting | Rule |
|---|---|
| `JWT_SECRET` | Changed from the default, at least 32 characters. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `ADMIN_PASSWORD` | Changed from the default, at least 12 characters. Only used when the database has no admin yet. Afterwards, change the password in Admin > Settings. |
| `COOKIE_SECURE` | `true`. The site must be served over HTTPS. |
| `SITE_URL` | The public `https://` address. Used for canonical links, the sitemap and share previews. |

In production, `/docs`, `/redoc` and `/openapi.json` are disabled, and every page is sent with a Content-Security-Policy, HSTS and other security headers.

`TRUSTED_PROXY_COUNT` tells the rate limiter how many proxies sit in front of the app. Only set it when the app can be reached through the proxy alone. Otherwise a client can forge `X-Forwarded-For` and dodge the login and contact limits.

### Option A: your own server (VPS) with Docker Compose

`docker-compose.yml` runs the app behind [Caddy](https://caddyserver.com), which gets and renews the HTTPS certificate. Point your domain's DNS A/AAAA record at the server, open ports 80 and 443, then:

```bash
cp deploy/.env.production.example deploy/.env.production   # fill it in
echo "DOMAIN=example.com" > .env                            # same host as SITE_URL
docker compose up -d --build
docker compose logs -f app                                  # watch the first start
```

The app has no public port; only Caddy can reach it. Its root filesystem is read-only, and all Linux capabilities are dropped.

### Option B: a container host (Render, Railway, Fly.io, ...)

Deploy the `Dockerfile` and:

- attach a persistent disk or volume mounted at `/data`, otherwise every redeploy wipes the content;
- set the variables from `deploy/.env.production.example` in the host's dashboard, plus `TRUSTED_PROXY_COUNT=1` and `FORWARDED_ALLOW_IPS=*`. The host's router is the only way to reach the container;
- keep a single instance;
- leave `PORT` alone if the host sets it. The container listens on `$PORT`, defaulting to 8000;
- use `/api/health` as the health check path. It returns 503 if the database can't be queried.

### Moving your current content to the server

Your local database and uploads are not in the image. Copy them over once with a backup archive:

```bash
# On your machine (from backend/): writes data/backups/portfolio-<time>.tar.gz
python -m app.backup create

# On the server: stop the app, restore into the volume, start again
docker compose stop app
docker compose run --rm --no-deps -v "$PWD/portfolio-<time>.tar.gz:/tmp/restore.tar.gz:ro" \
  --entrypoint python app -m app.backup restore /tmp/restore.tar.gz --yes
docker compose start app
```

The restored database keeps its existing admin user and password, so `ADMIN_PASSWORD` from the production settings is not used in that case.

### Backups

`python -m app.backup create` makes a consistent snapshot of the database (SQLite online backup) together with every uploaded file. It is safe to run while the site is live:

```bash
docker compose exec app python -m app.backup create            # saved under /data/backups/
docker compose cp app:/data/backups/. ./backups/                # copy archives off the server
```

Keep copies off the server. The admin JSON export (`/api/admin/export`) contains text content only, without uploaded files or messages.

### Updating

```bash
git pull
docker compose up -d --build    # migrations run automatically on start
```
