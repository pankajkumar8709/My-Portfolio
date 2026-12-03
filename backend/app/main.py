import asyncio
import contextlib
import hmac
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import cast
from xml.sax.saxutils import escape as xml_escape

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app.api.admin_auth import router as admin_auth_router
from app.api.admin_content import router as admin_content_router
from app.api.admin_integrations import router as admin_integrations_router
from app.api.admin_messages import router as admin_messages_router
from app.api.admin_misc import router as admin_misc_router
from app.api.admin_uploads import router as admin_uploads_router
from app.api.internal import router as internal_router
from app.api.public import router as public_router
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import Profile, Project
from app.services.seo import absolute, inject_head, meta_for_path, render_head
from app.services.sync_schedule import sync_loop
from app.services.uploads import content_type_for, read_upload


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(sync_loop()) if get_settings().github_sync_hours > 0 else None
    try:
        yield
    finally:
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task


app = FastAPI(
    title="Pankaj Kumar Mahto Portfolio",
    # API docs and the schema are for local development only.
    docs_url=None if get_settings().is_production else "/docs",
    redoc_url=None if get_settings().is_production else "/redoc",
    openapi_url=None if get_settings().is_production else "/openapi.json",
    lifespan=lifespan,
)
# Compress text responses (JS, CSS, HTML, JSON). The built JS shrinks to roughly a third.
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.include_router(public_router)
app.include_router(admin_auth_router)
app.include_router(admin_content_router)
app.include_router(admin_integrations_router)
app.include_router(admin_uploads_router)
app.include_router(admin_messages_router)
app.include_router(admin_misc_router)
app.include_router(internal_router)


# Only same-origin scripts run, with no eval. Inline styles are allowed because React and framer-motion set
# style attributes. Images may be any https URL, because project covers and screenshots can link to external images.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob: https:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "worker-src 'self' blob:; "
    "frame-src https://www.youtube-nocookie.com; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


# Render's health checker and the scheduled sync job call the API directly, not through Vercel.
# The sync endpoint has its own secret (CRON_SECRET).
ORIGIN_CHECK_EXEMPT = frozenset({"/api/health", "/api/internal/sync"})


@app.middleware("http")
async def security_headers(request: Request, call_next: object) -> Response:
    settings = get_settings()
    if settings.origin_secret and request.url.path not in ORIGIN_CHECK_EXEMPT:
        # Behind Vercel: only requests the proxy forwarded carry the secret. Direct hits on the
        # backend URL are refused, so the proxy's client-IP header can be trusted for rate limits.
        supplied = request.headers.get("x-origin-secret", "")
        if not hmac.compare_digest(supplied.encode(), settings.origin_secret.encode()):
            return JSONResponse({"detail": "Forbidden"}, status_code=403)
    response = await cast(object, call_next)(request)  # type: ignore[operator]
    if request.url.path.startswith("/api/admin/"):
        response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    # The page policy applies to HTML documents. Uploaded PDFs are left without it so the browser's
    # PDF viewer still works when the resume is opened in a new tab.
    if response.headers.get("content-type", "").startswith("text/html"):
        policy = CONTENT_SECURITY_POLICY + ("; upgrade-insecure-requests" if settings.cookie_secure else "")
        response.headers["Content-Security-Policy"] = policy
    if settings.cookie_secure:
        # Only sent when the site is served over HTTPS (COOKIE_SECURE=true).
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.get("/uploads/{filename}")
def serve_upload(filename: str) -> Response:
    """Serve an uploaded file (local development). In production Vercel serves /uploads from Supabase directly."""
    data = read_upload(filename)
    # Uploads get random UUID names, so a day of browser/CDN caching is safe. Only regenerated project
    # covers (cover-<slug>.png) reuse a name; after regenerating, the old image may show for up to a day.
    return Response(data, media_type=content_type_for(filename), headers={
        "Cache-Control": "public, max-age=86400",
        "Content-Disposition": f'inline; filename="{filename}"',
    })

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def site_base(request: Request) -> str:
    return get_settings().site_url.rstrip("/") or str(request.base_url).rstrip("/")


@app.get("/robots.txt", include_in_schema=False)
def robots(request: Request) -> Response:
    body = f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\n\nSitemap: {site_base(request)}/sitemap.xml\n"
    return Response(body, media_type="text/plain")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap(request: Request) -> Response:
    base = site_base(request)
    with SessionLocal() as session:
        slugs = list(session.scalars(select(Project.slug).where(Project.is_visible.is_(True)).order_by(Project.sort_order)))
    paths = ["/", *[f"/projects/{slug}" for slug in slugs]]
    entries = "".join(f"<url><loc>{xml_escape(absolute(base, path))}</loc></url>" for path in paths)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'
    return Response(xml, media_type="application/xml")


if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def frontend(path: str, request: Request) -> Response:
        if path == "api" or path.startswith("api/"):
            # Unknown API routes get a JSON 404, not the HTML app shell.
            raise HTTPException(status_code=404, detail="Not found")
        requested = FRONTEND_DIST / path
        if path and requested.is_file() and FRONTEND_DIST in requested.resolve().parents:
            return FileResponse(requested)
        html = (FRONTEND_DIST / "index.html").read_text(encoding="utf-8")
        with SessionLocal() as session:
            meta = meta_for_path(session, path)
            if meta is None:
                return HTMLResponse(html)
            profile = session.get(Profile, 1)
            if profile is None:
                return HTMLResponse(html)
            html = inject_head(html, render_head(meta, profile, site_base(request)))
        return HTMLResponse(html, status_code=meta.status_code)