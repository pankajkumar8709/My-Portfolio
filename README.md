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

The example `.env` is only for local development. Before setting `APP_ENV=production`, replace `JWT_SECRET` with a random value of at least 32 characters, set a unique `ADMIN_PASSWORD` of at least 12 characters, and set `COOKIE_SECURE=true` when serving over HTTPS. SQLite foreign keys and WAL are enabled for each connection. Rate limits are in memory and reset when the server restarts.

For an explicitly fake local heatmap only, run `python -m app.seed.demo_activity --demo`. It refuses to run in production and never runs as part of the normal seed.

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
pytest

# Frontend (from frontend/)
npx tsc --noEmit
npm run lint
npm run build
```

Build the frontend and run FastAPI from `backend/` to serve the built `frontend/dist` files and `/api` on one origin.
