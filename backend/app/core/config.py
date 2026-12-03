from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "change-me-to-a-long-random-string-32chars"
DEFAULT_ADMIN_PASSWORD = "change-this-password"


def normalize_database_url(url: str) -> str:
    """Make Supabase/Heroku style Postgres URLs use the psycopg 3 driver and TLS.

    `postgres://` and `postgresql://` would otherwise select psycopg2, which is not installed.
    """
    url = url.strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+psycopg://" + url.removeprefix(prefix)
            break
    if url.startswith("postgresql+psycopg://") and "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


class Settings(BaseSettings):
    app_env: str = "development"
    # Local development uses SQLite; production uses Supabase Postgres (session pooler URL).
    database_url: str = "sqlite:///./data/portfolio.db"
    jwt_secret: str = DEFAULT_JWT_SECRET
    admin_username: str = "admin"
    admin_password: str = DEFAULT_ADMIN_PASSWORD
    github_username: str = "pankajkumar8709"
    github_token: str = ""
    leetcode_username: str = "pankaj8709"
    cookie_secure: bool = False
    # Number of reverse proxies in front of the app (0 = none). Used to find the real client IP.
    trusted_proxy_count: int = 0
    # Public base URL, e.g. https://example.com. Used for canonical links, sitemap and share tags.
    site_url: str = ""
    # Shared secret that a front proxy (Vercel) adds to every request as the X-Origin-Secret header.
    # When set, the API rejects requests without it, so nobody can bypass the proxy. Empty disables the check.
    origin_secret: str = ""
    # Header that carries the visitor's IP when the app sits behind a proxy that sets it reliably
    # (Vercel sends x-real-ip). Only honoured together with ORIGIN_SECRET, so it cannot be forged.
    client_ip_header: str = ""
    # Activity data older than this many hours is refreshed on startup and by the in-process schedule.
    # 0 disables automatic syncing (the admin "Sync now" button and the cron endpoint still work).
    github_sync_hours: int = 6
    # Secret for POST /api/internal/sync, called by the scheduled GitHub Action. Empty disables the endpoint.
    cron_secret: str = ""

    # File storage. With SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY set, uploads go to Supabase Storage;
    # otherwise they are kept in UPLOAD_DIR on the local disk (development and tests).
    upload_dir: str = "./uploads"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_bucket: str = "uploads"

    # Contact form notifications through the Resend HTTP API. Disabled when RESEND_API_KEY is empty.
    resend_api_key: str = ""
    # Without a verified domain, Resend only allows onboarding@resend.dev, sending to your own account email.
    resend_from: str = "Portfolio <onboarding@resend.dev>"
    notify_email: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        return normalize_database_url(value)

    @field_validator("supabase_url")
    @classmethod
    def _bare_supabase_url(cls, value: str) -> str:
        """Keep only https://<ref>.supabase.co. The dashboard shows URLs such as .../rest/v1/, which break Storage calls."""
        value = value.strip()
        if not value:
            return ""
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("SUPABASE_URL must look like https://<project-ref>.supabase.co")
        return f"{parsed.scheme}://{parsed.netloc}"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.client_ip_header and len(self.origin_secret) < 32:
            raise ValueError("CLIENT_IP_HEADER requires ORIGIN_SECRET (at least 32 characters), or the IP header could be forged")
        if self.origin_secret and len(self.origin_secret) < 32:
            raise ValueError("ORIGIN_SECRET must be at least 32 characters")
        if self.cron_secret and len(self.cron_secret) < 32:
            raise ValueError("CRON_SECRET must be at least 32 characters")
        if bool(self.supabase_url) != bool(self.supabase_service_role_key):
            raise ValueError("Set both SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY, or neither")
        if self.app_env == "production":
            problems = []
            if self.jwt_secret == DEFAULT_JWT_SECRET or len(self.jwt_secret) < 32:
                problems.append("JWT_SECRET must be changed and at least 32 characters")
            if self.admin_password == DEFAULT_ADMIN_PASSWORD or len(self.admin_password) < 12:
                problems.append("ADMIN_PASSWORD must be changed and at least 12 characters")
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true (the site must be served over HTTPS)")
            if not self.site_url.startswith("https://"):
                problems.append("SITE_URL must be the public https:// address, e.g. https://example.com")
            if self.database_url.startswith("sqlite"):
                problems.append("DATABASE_URL must point at Postgres (Render's free disk is wiped on every restart)")
            if not self.uses_supabase_storage:
                problems.append("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required (local uploads would be lost)")
            if problems:
                raise ValueError("Invalid production settings: " + "; ".join(problems))
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def uses_supabase_storage(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()
