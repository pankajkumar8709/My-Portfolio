from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import internal
from app.core import ratelimit
from app.core.config import get_settings
from app.core.db import Base, get_db
from app.main import app
from app.models import IntegrationState

SECRET = "c" * 40


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    ratelimit.reset_all()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override() -> Iterator[Session]:
        with factory() as session:
            yield session

    async def fake_sync(session: Session, source: str) -> IntegrationState:
        return IntegrationState(source=source, username="u", ok=True, message=f"{source} synced", stats={})

    monkeypatch.setattr(internal, "run_sync", fake_sync)
    monkeypatch.setattr(get_settings(), "github_sync_hours", 0)  # no background loop during tests
    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    ratelimit.reset_all()


def test_endpoint_is_off_without_a_cron_secret(client: TestClient) -> None:
    assert client.post("/api/internal/sync").status_code == 404


def test_wrong_secret_is_refused(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "cron_secret", SECRET)
    assert client.post("/api/internal/sync").status_code == 403
    assert client.post("/api/internal/sync", headers={"x-cron-secret": "nope"}).status_code == 403


def test_valid_secret_syncs_every_source(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "cron_secret", SECRET)
    response = client.post("/api/internal/sync", headers={"x-cron-secret": SECRET})
    assert response.status_code == 200
    assert response.json() == {"github": {"ok": True, "message": "github synced"},
                               "leetcode": {"ok": True, "message": "leetcode synced"}}


def test_cron_call_bypasses_the_origin_check_but_not_its_own_secret(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "cron_secret", SECRET)
    monkeypatch.setattr(get_settings(), "origin_secret", "o" * 40)
    assert client.post("/api/internal/sync", headers={"x-cron-secret": SECRET}).status_code == 200
    assert client.post("/api/internal/sync").status_code == 403
    assert client.get("/api/profile").status_code == 403  # everything else still needs the proxy secret
