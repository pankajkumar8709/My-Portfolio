# Pankaj Kumar Mahto — Portfolio

A dark, responsive portfolio. The React 18 + TypeScript frontend sits in front of a FastAPI backend.

| | Local development | Production (all free tiers) |
|---|---|---|
| Frontend | Vite on port 5173 | Vercel |
| API | FastAPI on port 8000 | Render (free web service) |
| Database | SQLite (`backend/data/portfolio.db`) | Supabase Postgres |
| Uploaded files | `backend/uploads/` | Supabase Storage (public bucket `uploads`) |
| Contact emails | off, unless `RESEND_API_KEY` is set | Resend HTTP API |

The browser only ever talks to one origin. In development Vite forwards `/api` and `/uploads` to FastAPI. In production Vercel forwards `/api` to Render and `/uploads` to Supabase Storage. The login cookie therefore stays first-party, and no CORS setup is needed.

## Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
python -m app.seed.seed_data
uvicorn app.main:app --reload --port 8000
```

`.env.example` lists every setting. Rate limits are kept in memory and reset when the server restarts.

Activity comes from GitHub and LeetCode. Set `GITHUB_USERNAME`, `GITHUB_TOKEN` (needed for the contribution calendar) and `LEETCODE_USERNAME`. When the stored data is older than `GITHUB_SYNC_HOURS`, the app refreshes it shortly after starting and then checks hourly. `0` turns the automatic refresh off. The admin Integrations page shows the sync status and has a Sync now button. The first GitHub sync backfills history back to account creation. LeetCode uses an unofficial endpoint and counts all submissions, not only accepted ones.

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

## Deployment (free: Vercel + Render + Supabase + Resend)

No Docker is needed. Vercel and Render build directly from the GitHub repository.

### How requests flow

```
Browser ──> Vercel (your-site.vercel.app)
             ├─ /, /projects/..., /admin/...  React app (static files)
             ├─ /api/*            ──> Render  (adds the secret x-origin-secret header)
             ├─ /sitemap.xml, /robots.txt ──> Render
             └─ /uploads/<file>   ──> Supabase Storage public URL
Render (FastAPI) ──> Supabase Postgres (session pooler) and Storage (service-role key)
                 ──> Resend (contact emails), GitHub and LeetCode (activity)
GitHub Actions (daily) ──> Render /api/internal/sync (secret x-cron-secret header)
```

The API refuses any request that lacks the Vercel secret, except `/api/health` (Render's health check) and `/api/internal/sync`, which has its own secret. Nobody can bypass Vercel, and rate limits use the visitor's real IP from Vercel's `x-real-ip` header.

### 1. Supabase (database and files)

1. Create a project at [supabase.com](https://supabase.com). Pick the Mumbai (`ap-south-1`) or Singapore region, and save the database password.
2. Copy these values:
   - **Database URL:** **Connect > Session pooler**, port 5432. Copy the URI and fill in your password. Render cannot reach the IPv6-only direct connection, so use the session pooler.
   - **Project URL:** **Project Settings > Data API**, e.g. `https://abcd1234.supabase.co`.
   - **Service-role key:** **Project Settings > API Keys > `service_role`**. It is secret and belongs on the server only.
3. You don't need to create the bucket by hand. The migration in step 2 creates a public bucket named `uploads`.

### 2. Move your current content to Supabase (one time, from your machine)

In `backend/.env`, set the three Supabase values temporarily:

```env
DATABASE_URL=postgresql://postgres.abcd1234:YOUR-PASSWORD@aws-0-ap-south-1.pooler.supabase.com:5432/postgres
SUPABASE_URL=https://abcd1234.supabase.co
SUPABASE_SERVICE_ROLE_KEY=...service_role key...
```

Then, from `backend/`:

```bash
python -m app.migrate_to_supabase
```

The script creates the tables (`alembic upgrade head`) and the bucket. It uploads every file your content references, copies all rows with their IDs, and checks that row counts and files match. It only reads the local SQLite database and `uploads/` folder. If the Supabase database already has rows, for example placeholder content from an earlier deploy, it stops; add `--replace` to overwrite them.

Afterwards, change `backend/.env` back to SQLite for local work, or keep the Supabase values to develop against production data.

Your admin username and password come along with the data. Make sure the password has at least 12 characters (**Admin > Settings**).

### 3. Resend (contact-form emails)

1. Create an account at [resend.com](https://resend.com), then go to **API Keys > Create API key** with "Sending access".
2. Without a domain of your own, keep `RESEND_FROM=Portfolio <onboarding@resend.dev>`, and set `NOTIFY_EMAIL` to the email address of your Resend account. That is the only recipient Resend allows until you verify a domain. Free tier: 100 emails per day, 3,000 per month.

### 4. Render (API)

1. Push the repository to GitHub.
2. Generate two secrets, for `ORIGIN_SECRET` and `CRON_SECRET`: `python -c "import secrets; print(secrets.token_urlsafe(48))"`
3. In the Render Dashboard, go to **New > Blueprint** and select the repository. `render.yaml` creates the free web service `portfolio-api`. Enter the values it asks for:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Supabase session pooler URI (step 1) |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | from step 1 |
| `SITE_URL` | your Vercel address, e.g. `https://pankaj-portfolio.vercel.app` (you choose the name in step 5) |
| `ORIGIN_SECRET` | secret #1 |
| `CRON_SECRET` | secret #2 |
| `ADMIN_PASSWORD` | 12+ characters. Only used if the database has no admin yet, so it is ignored after the migration. |
| `GITHUB_TOKEN` | a GitHub token with read-only access to public data |
| `RESEND_API_KEY`, `NOTIFY_EMAIL` | from step 3 |

`JWT_SECRET` is generated automatically. Every start runs `alembic upgrade head` and the seed (which creates the admin only if none exists), then uvicorn. After the first deploy, note the service URL, e.g. `https://portfolio-api.onrender.com`.

### 5. Vercel (frontend)

1. Edit `frontend/vercel.json`:
   - If your Render URL is not `https://portfolio-api.onrender.com`, replace it in both places.
   - Replace `YOUR-PROJECT-REF` with your Supabase project ref, the `abcd1234` in `https://abcd1234.supabase.co`.

   Commit and push.
2. In Vercel, go to **Add New > Project** and import the repository. Set **Root Directory** to `frontend`. The Vite preset fills in `npm run build` and `dist`.
3. Under **Environment Variables**, add `ORIGIN_SECRET` with secret #1, then deploy.
4. If the final address differs from `SITE_URL`, update `SITE_URL` on Render.

### 6. Daily sync (GitHub Actions)

In GitHub, go to **Settings > Secrets and variables > Actions** and add two secrets:

- `RENDER_API_URL`: the Render URL;
- `CRON_SECRET`: secret #2.

`.github/workflows/daily-sync.yml` then runs every day at 06:00 IST. It refreshes the activity data, wakes Render, and gives Supabase enough activity to keep it from pausing the free project. To run it once by hand: **Actions > Daily activity sync > Run workflow**.

### After deploying, check

- `https://<render-url>/api/health` returns `{"status":"ok"}`.
- `https://<render-url>/api/profile` returns `403`, which shows direct access is blocked.
- The site loads, project covers and certificates appear, and the resume opens.
- Admin login works, and you can edit a project and upload an image.
- A contact-form message arrives in your inbox.
- The heatmap year buttons load data, and the daily sync workflow succeeds.

### Backups

`python -m app.backup create` writes `backups/portfolio-<time>.tar.gz`. The archive holds every table as JSON plus every stored file, and works with SQLite or Postgres and with local or Supabase storage. Run it from your machine with the Supabase values in `backend/.env`. `python -m app.backup restore <file> --yes` replaces all content with an archive. The target must be on the same schema version, so run `alembic upgrade head` first.

The Supabase free plan has no downloadable backups, so take one regularly. The admin JSON export (`/api/admin/export`) holds text content only.

### Free-tier limits to know

| Service | Limit | Effect here |
|---|---|---|
| Render free | Sleeps after 15 idle minutes; waking takes about a minute. 512 MB RAM. | The first visit after a quiet period loads slowly. Rate limits reset while it sleeps. |
| Supabase free | Pauses after a week without database activity. 500 MB database, 1 GB storage. | The daily sync keeps it active. This content uses well under 1% of both. |
| Resend free | 100 emails per day. Only to your own address until a domain is verified. | Fine for contact notifications. |
| Vercel Hobby | For personal, non-commercial projects. | A personal portfolio qualifies. |

Because Vercel serves the pages as static files, every page shares the default share preview from `frontend/index.html`. Browser tab titles still change per page.
