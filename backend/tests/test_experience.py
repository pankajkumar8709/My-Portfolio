from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.db import Base, get_db
from app.core.security import COOKIE_NAME, create_access_token
from app.main import app
from app.models import AdminUser, Profile

CSRF = {"X-Requested-With": "portfolio-admin"}
JOB = {"role": "ML Intern", "company": "Acme AI", "start_date": "2026-05-01", "end_date": "2026-07-31",
       "highlights": ["Built a RAG pipeline", "  "], "tech_stack": ["Python", "FastAPI"]}


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(AdminUser(id=1, username="admin", password_hash="x"))
        session.add(Profile(id=1, full_name="Ann", headline="Dev", subheadline="s", typed_titles=[], about_md="", email="a@b.co",
                            location="Here", github_url="https://github.com/a", linkedin_url="https://linkedin.com/in/a",
                            open_to_work=True, meta_title="t", meta_description="d"))
        session.commit()

    def override() -> Iterator[Session]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def login(client: TestClient) -> None:
    client.cookies.set(COOKIE_NAME, create_access_token(1))


def test_section_is_hidden_by_default_even_with_entries(client: TestClient) -> None:
    login(client)
    assert client.post("/api/admin/experience", json=JOB, headers=CSRF).status_code == 201
    assert client.get("/api/profile").json()["show_experience"] is False
    assert client.get("/api/experience").json() == []


def test_admin_routes_need_login_and_csrf(client: TestClient) -> None:
    assert client.post("/api/admin/experience", json=JOB, headers=CSRF).status_code == 401
    assert client.put("/api/admin/sections/experience", json={"visible": True}, headers=CSRF).status_code == 401
    login(client)
    assert client.post("/api/admin/experience", json=JOB).status_code in (400, 403)


def test_switching_section_on_shows_only_visible_entries(client: TestClient) -> None:
    login(client)
    shown = client.post("/api/admin/experience", json=JOB, headers=CSRF).json()
    client.post("/api/admin/experience", json={**JOB, "role": "Hidden role", "is_visible": False}, headers=CSRF)
    assert client.put("/api/admin/sections/experience", json={"visible": True}, headers=CSRF).json() == {"visible": True}

    items = client.get("/api/experience").json()
    assert [item["role"] for item in items] == ["ML Intern"]
    assert items[0]["highlights"] == ["Built a RAG pipeline"]
    assert client.get("/api/profile").json()["show_experience"] is True

    client.put("/api/admin/sections/experience", json={"visible": False}, headers=CSRF)
    assert client.get("/api/experience").json() == []
    assert any(row["id"] == shown["id"] for row in client.get("/api/admin/experience").json())


def test_saving_profile_does_not_reset_the_section_switch(client: TestClient) -> None:
    login(client)
    client.put("/api/admin/sections/experience", json={"visible": True}, headers=CSRF)
    profile = client.get("/api/admin/profile").json()
    payload = {key: profile[key] for key in ("full_name", "headline", "subheadline", "typed_titles", "about_md", "email", "location",
                                             "github_url", "linkedin_url", "photo_path", "resume_path", "open_to_work",
                                             "meta_title", "meta_description")}
    assert client.put("/api/admin/profile", json=payload, headers=CSRF).status_code == 200
    assert client.get("/api/profile").json()["show_experience"] is True


@pytest.mark.parametrize(("change", "message"), [
    ({"end_date": None}, "end date"),
    ({"end_date": "2026-04-01"}, "on or after"),
    ({"company_url": "javascript:alert(1)"}, "http"),
])
def test_invalid_experience_is_rejected(client: TestClient, change: dict[str, object], message: str) -> None:
    login(client)
    response = client.post("/api/admin/experience", json={**JOB, **change}, headers=CSRF)
    assert response.status_code == 422 and message in response.text


def test_current_role_clears_end_date(client: TestClient) -> None:
    login(client)
    row = client.post("/api/admin/experience", json={**JOB, "is_current": True}, headers=CSRF).json()
    assert row["is_current"] is True and row["end_date"] is None
