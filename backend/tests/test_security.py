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
}


def test_valid_production_settings_load() -> None:
    assert Settings(_env_file=None, **PRODUCTION).is_production


@pytest.mark.parametrize(("change", "message"), [
    ({"jwt_secret": "short"}, "JWT_SECRET"),
    ({"admin_password": "change-this-password"}, "ADMIN_PASSWORD"),
    ({"cookie_secure": False}, "COOKIE_SECURE"),
    ({"site_url": "http://example.com"}, "SITE_URL"),
    ({"site_url": ""}, "SITE_URL"),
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
