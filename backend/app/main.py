from pathlib import Path
from typing import cast

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api.admin_activity import router as admin_activity_router
from app.api.admin_auth import router as admin_auth_router
from app.api.admin_content import router as admin_content_router
from app.api.admin_messages import router as admin_messages_router
from app.api.admin_misc import router as admin_misc_router
from app.api.admin_uploads import router as admin_uploads_router
from app.api.public import router as public_router
from app.core.config import get_settings
from app.services.uploads import upload_path

app = FastAPI(title="Pankaj Kumar Mahto Portfolio", docs_url=None if get_settings().app_env == "production" else "/docs")
app.include_router(public_router)
app.include_router(admin_auth_router)
app.include_router(admin_content_router)
app.include_router(admin_activity_router)
app.include_router(admin_uploads_router)
app.include_router(admin_messages_router)
app.include_router(admin_misc_router)


@app.middleware("http")
async def security_headers(request: Request, call_next: object) -> Response:
    response = await cast(object, call_next)(request)  # type: ignore[operator]
    if request.url.path.startswith("/api/admin/"):
        response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/uploads/{filename}")
def serve_upload(filename: str) -> FileResponse:
    path = upload_path(filename)
    return FileResponse(path, filename=path.name, content_disposition_type="inline")


FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (FRONTEND_DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def frontend(path: str) -> FileResponse:
        requested = FRONTEND_DIST / path
        if path and requested.is_file() and FRONTEND_DIST in requested.resolve().parents:
            return FileResponse(requested)
        return FileResponse(FRONTEND_DIST / "index.html")
