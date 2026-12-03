from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import ratelimit
from app.core.config import Settings
from app.core.db import Base, get_db
from app.core.security import COOKIE_NAME, hash_password
from app.main import FRONTEND_DIST, app
from app.models import AdminUser

CSRF = {"X-Requested-With": "portfolio-admin"}
PASSWORD = "correct-horse-battery"
GOOD = {"username": "admin", "password": PASSWORD}
BAD = {"username": "admin", "password": "wrong-password-123"}
HAS_FRONTEND = (FRONTEND_DIST / "assets").is_dir()


@pytest.fixture
def client() -> Iterator[TestClient]:
    ratelimit.reset_all()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(AdminUser(id=1, username="admin", password_hash=hash_password(PASSWORD)))
        session.commit()

    def override() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    ratelimit.reset_all()


def test_login_sets_hardened_cookie(client: TestClient) -> None:
    response = client.post("/api/admin/login", json=GOOD)
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.get("/api/admin/me").json() == {"username": "admin"}


@pytest.mark.parametrize("payload", [BAD, {"username": "nobody", "password": PASSWORD}])
def test_wrong_username_or_password_gives_the_same_error(client: TestClient, payload: dict[str, str]) -> None:
    response = client.post("/api/admin/login", json=payload)
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_successful_logins_do_not_use_up_the_limit(client: TestClient) -> None:
    for _ in range(8):
        assert client.post("/api/admin/login", json=GOOD).status_code == 200


def test_repeated_failures_lock_the_ip(client: TestClient) -> None:
    for _ in range(4):
        assert client.post("/api/admin/login", json=BAD).status_code == 401
    assert client.post("/api/admin/login", json=GOOD).status_code == 200
    assert client.post("/api/admin/login", json=BAD).status_code == 401
    assert client.post("/api/admin/login", json=GOOD).status_code == 429


def test_logout_invalidates_the_token_server_side(client: TestClient) -> None:
    client.post("/api/admin/login", json=GOOD)
    stolen = client.cookies.get(COOKIE_NAME)
    assert client.post("/api/admin/logout", headers=CSRF).status_code == 200
    client.cookies.set(COOKIE_NAME, stolen)
    assert client.get("/api/admin/me").status_code == 401


def test_password_change_ends_other_sessions_but_keeps_this_one(client: TestClient) -> None:
    client.post("/api/admin/login", json=GOOD)
    old = client.cookies.get(COOKIE_NAME)
    body = {"current_password": PASSWORD, "new_password": "a-brand-new-password"}
    assert client.put("/api/admin/password", json=body, headers=CSRF).status_code == 200
    assert client.get("/api/admin/me").status_code == 200
    client.cookies.set(COOKIE_NAME, old)
    assert client.get("/api/admin/me").status_code == 401


def test_forged_or_tampered_tokens_are_rejected(client: TestClient) -> None:
    client.cookies.set(COOKIE_NAME, "not-a-jwt")
    assert client.get("/api/admin/me").status_code == 401


def test_health_checks_the_database(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_security_headers_on_api_responses(client: TestClient) -> None:
    headers = client.get("/api/health").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert "camera=()" in headers["permissions-policy"]
    assert "content-security-policy" not in headers  # JSON needs no page policy


@pytest.mark.skipif(not HAS_FRONTEND, reason="frontend/dist is not built")
def test_html_pages_get_a_content_security_policy(client: TestClient) -> None:
    policy = client.get("/").headers["content-security-policy"]
    assert "script-src 'self'" in policy and "frame-ancestors 'none'" in policy and "object-src 'none'" in policy


@pytest.mark.skipif(not HAS_FRONTEND, reason="frontend/dist is not built")
def test_unknown_api_paths_return_json_404(client: TestClient) -> None:
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")


PRODUCTION = {
    "app_env": "production", "jwt_secret": "x" * 48, "admin_password": "a-long-admin-password",
    "cookie_secure": True, "site_url": "https://example.com",
    "database_url": "postgresql://user:pass@aws-0-ap-south-1.pooler.supabase.com:5432/postgres",
    "supabase_url": "https://abc.supabase.co", "supabase_service_role_key": "service-key",
}


def test_valid_production_settings_load() -> None:
    assert Settings(_env_file=None, **PRODUCTION).is_production


@pytest.mark.parametrize(("change", "message"), [
    ({"jwt_secret": "short"}, "JWT_SECRET"),
    ({"admin_password": "change-this-password"}, "ADMIN_PASSWORD"),
    ({"cookie_secure": False}, "COOKIE_SECURE"),
    ({"site_url": "http://example.com"}, "SITE_URL"),
    ({"site_url": ""}, "SITE_URL"),
    ({"database_url": "sqlite:///./data/portfolio.db"}, "DATABASE_URL"),
    ({"supabase_url": "", "supabase_service_role_key": ""}, "SUPABASE_URL"),
    ({"supabase_service_role_key": ""}, "SUPABASE_URL"),
    ({"cron_secret": "short"}, "CRON_SECRET"),
])
def test_unsafe_production_settings_are_refused(change: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        Settings(_env_file=None, **{**PRODUCTION, **change})


def test_rate_limit_buckets_are_pruned(monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import UTC, datetime, timedelta

    ratelimit.reset_all()
    old = datetime.now(UTC) - timedelta(days=2)
    ratelimit._WINDOWS["stale:1.2.3.4"].append(old)
    monkeypatch.setattr(ratelimit, "_calls", ratelimit._SWEEP_EVERY - 1)
    ratelimit.is_limited("fresh", limit=1, window=timedelta(minutes=1))
    assert "stale:1.2.3.4" not in ratelimit._WINDOWS


SECRET = "s" * 40


def test_origin_secret_blocks_requests_that_skip_the_proxy(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "origin_secret", SECRET)
    assert client.get("/api/profile").status_code == 403
    assert client.get("/api/profile", headers={"x-origin-secret": "wrong"}).status_code == 403
    assert client.post("/api/admin/login", json=GOOD).status_code == 403
    assert client.get("/api/stats", headers={"x-origin-secret": SECRET}).status_code == 200
    # Render's health checker calls the service directly, without the secret.
    assert client.get("/api/health").status_code == 200


def test_client_ip_header_separates_visitors_behind_the_proxy(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "origin_secret", SECRET)
    monkeypatch.setattr(get_settings(), "client_ip_header", "x-real-ip")
    first = {"x-origin-secret": SECRET, "x-real-ip": "198.51.100.1"}
    second = {"x-origin-secret": SECRET, "x-real-ip": "198.51.100.2"}
    for _ in range(5):
        client.post("/api/admin/login", json=BAD, headers=first)
    assert client.post("/api/admin/login", json=GOOD, headers=first).status_code == 429
    assert client.post("/api/admin/login", json=GOOD, headers=second).status_code == 200


@pytest.mark.parametrize("change", [
    {"client_ip_header": "x-real-ip"},
    {"client_ip_header": "x-real-ip", "origin_secret": "short"},
    {"origin_secret": "short"},
])
def test_client_ip_header_needs_a_strong_origin_secret(change: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{**PRODUCTION, **change})


def test_uploads_are_cacheable(client: TestClient, tmp_path: object, monkeypatch: pytest.MonkeyPatch) -> None:
    from pathlib import Path

    from app.core.config import get_settings

    folder = Path(str(tmp_path))
    (folder / "picture.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    monkeypatch.setattr(get_settings(), "upload_dir", str(folder))
    response = client.get("/uploads/picture.png")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "public, max-age=86400"
