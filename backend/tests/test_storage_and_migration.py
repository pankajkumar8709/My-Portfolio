import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import normalize_database_url
from app.core.db import Base, make_engine
from app.datatransfer import copy_files, read_rows, referenced_files, row_counts, write_rows
from app.models import IntegrationState, Profile, Skill, SkillCategory
from app.services import uploads
from app.services.storage import LocalStorage, StorageError, SupabaseStorage, check_name
from app.services.sync_schedule import is_stale

# --- database URLs ---------------------------------------------------------------------------------

@pytest.mark.parametrize(("raw", "expected"), [
    ("postgresql://u:p@host:5432/postgres", "postgresql+psycopg://u:p@host:5432/postgres?sslmode=require"),
    ("postgres://u:p@host:5432/postgres", "postgresql+psycopg://u:p@host:5432/postgres?sslmode=require"),
    ("postgresql://u:p@host/db?sslmode=disable", "postgresql+psycopg://u:p@host/db?sslmode=disable"),
    ("postgresql://u:p@host/db?application_name=x", "postgresql+psycopg://u:p@host/db?application_name=x&sslmode=require"),
    ("sqlite:///./data/portfolio.db", "sqlite:///./data/portfolio.db"),
])
def test_database_urls_use_psycopg_and_tls(raw: str, expected: str) -> None:
    assert normalize_database_url(raw) == expected


# --- storage ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("pasted", [
    "https://abc.supabase.co", "https://abc.supabase.co/", "https://abc.supabase.co/rest/v1/",
    "  https://abc.supabase.co/storage/v1?x=1  ",
])
def test_supabase_url_is_reduced_to_the_bare_project_url(pasted: str) -> None:
    from app.core.config import Settings

    settings = Settings(_env_file=None, supabase_url=pasted, supabase_service_role_key="k")
    assert settings.supabase_url == "https://abc.supabase.co"


def test_supabase_url_must_be_a_url() -> None:
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError, match="SUPABASE_URL"):
        Settings(_env_file=None, supabase_url="abc.supabase.co", supabase_service_role_key="k")


@pytest.mark.parametrize("name", ["../secret", "a/b.png", "", ".hidden", "x" * 300, "bad name.png"])
def test_unsafe_file_names_are_rejected(name: str) -> None:
    with pytest.raises(ValueError):
        check_name(name)


def test_local_storage_round_trip(tmp_path: Path) -> None:
    store = LocalStorage(tmp_path)
    store.save("a.png", b"1", "image/png")
    assert store.read("a.png") == b"1" and store.list_names() == ["a.png"]
    store.delete(["a.png"])
    assert store.read("a.png") is None


class FakeSupabase:
    """Just enough of the Supabase Storage API to exercise the client."""

    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.requests: list[httpx.Request] = []
        self.buckets: set[str] = set()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.headers["authorization"] == "Bearer service-key" and request.headers["apikey"] == "service-key"
        path = request.url.path.removeprefix("/storage/v1")
        if request.method == "POST" and path.startswith("/object/list/"):
            return httpx.Response(200, json=[{"id": "1", "name": name} for name in sorted(self.objects)])
        if request.method == "POST" and path.startswith("/object/uploads/"):
            self.objects[path.rsplit("/", 1)[1]] = (request.content, request.headers["content-type"])
            return httpx.Response(200, json={"Key": path})
        if request.method == "GET" and path.startswith("/object/uploads/"):
            item = self.objects.get(path.rsplit("/", 1)[1])
            return httpx.Response(200, content=item[0]) if item else httpx.Response(400, json={"statusCode": "404"})
        if request.method == "DELETE" and path == "/object/uploads":
            for name in json.loads(request.content)["prefixes"]:
                self.objects.pop(name, None)
            return httpx.Response(200, json=[])
        if request.method == "GET" and path.startswith("/bucket/"):
            return httpx.Response(200 if path.rsplit("/", 1)[1] in self.buckets else 400, json={})
        if request.method == "POST" and path == "/bucket":
            body = json.loads(request.content)
            assert body["public"] is True
            self.buckets.add(body["id"])
            return httpx.Response(200, json={"name": body["id"]})
        return httpx.Response(500)


def supabase(fake: FakeSupabase) -> SupabaseStorage:
    return SupabaseStorage("https://abc.supabase.co/", "service-key", "uploads", transport=httpx.MockTransport(fake))


def test_supabase_storage_save_read_list_delete() -> None:
    fake = FakeSupabase()
    store = supabase(fake)
    store.save("cover.webp", b"img", "image/webp")
    upload = fake.requests[-1]
    assert str(upload.url) == "https://abc.supabase.co/storage/v1/object/uploads/cover.webp"
    assert upload.headers["x-upsert"] == "true" and upload.headers["content-type"] == "image/webp"
    assert store.read("cover.webp") == b"img"
    assert store.read("missing.png") is None
    assert store.list_names() == ["cover.webp"]
    store.delete(["cover.webp"])
    assert store.list_names() == []
    assert store.public_url("x.png") == "https://abc.supabase.co/storage/v1/object/public/uploads/x.png"


def test_supabase_bucket_is_created_once() -> None:
    fake = FakeSupabase()
    store = supabase(fake)
    assert store.ensure_bucket(5_000_000, ["image/png"]) is True
    assert store.ensure_bucket(5_000_000, ["image/png"]) is False


def test_supabase_errors_become_storage_errors() -> None:
    store = SupabaseStorage("https://abc.supabase.co", "k", "uploads",
                            transport=httpx.MockTransport(lambda request: httpx.Response(403, text="denied")))
    with pytest.raises(StorageError, match="HTTP 403"):
        store.save("a.png", b"1", "image/png")


def test_read_upload_hides_bad_names_and_storage_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(HTTPException) as error:
        uploads.read_upload("../../etc/passwd")
    assert error.value.status_code == 404

    class Broken:
        def read(self, name: str) -> bytes | None:
            raise StorageError("down")

    monkeypatch.setattr(uploads, "get_storage", lambda: Broken())
    with pytest.raises(HTTPException) as error:
        uploads.read_upload("a.png")
    assert error.value.status_code == 502


# --- data transfer (SQLite -> SQLite here; the real Postgres run is in the deployment checks) -------

def seeded(path: Path):
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        category = SkillCategory(name="Languages", sort_order=0)
        session.add(category)
        session.flush()
        session.add(Skill(category_id=category.id, name="Python", is_visible=True, sort_order=0))
        session.add(Profile(id=1, full_name="Ann", headline="Dev", subheadline="s", typed_titles=["a"], about_md="", email="a@b.co",
                            location="x", github_url="https://github.com/a", linkedin_url="https://linkedin.com/in/a",
                            photo_path="/uploads/me.jpg", resume_path="/uploads/cv.pdf", open_to_work=True,
                            meta_title="t", meta_description="d"))
        session.add(IntegrationState(source="github", username="a", stats={"total": 3}, ok=True,
                                     last_success_at=datetime(2026, 1, 1, tzinfo=UTC)))
        session.commit()
    return engine


def test_write_rows_copies_everything_and_keeps_ids(tmp_path: Path) -> None:
    source, target = seeded(tmp_path / "a.db"), make_engine(f"sqlite:///{(tmp_path / 'b.db').as_posix()}")
    Base.metadata.create_all(target)
    write_rows(target, read_rows(source), replace=False)
    assert row_counts(target) == row_counts(source)
    with Session(target) as session:
        assert session.get(Profile, 1).typed_titles == ["a"]  # type: ignore[union-attr]
        assert session.get(IntegrationState, "github").stats == {"total": 3}  # type: ignore[union-attr]


def test_write_rows_refuses_to_overwrite_without_replace(tmp_path: Path) -> None:
    source, target = seeded(tmp_path / "a.db"), seeded(tmp_path / "b.db")
    with pytest.raises(RuntimeError, match="--replace"):
        write_rows(target, read_rows(source), replace=False)
    write_rows(target, read_rows(source), replace=True)
    assert row_counts(target) == row_counts(source)


def test_referenced_files_and_copy(tmp_path: Path) -> None:
    rows = read_rows(seeded(tmp_path / "a.db"))
    assert referenced_files(rows) == {"me.jpg", "cv.pdf"}
    source, target = LocalStorage(tmp_path / "src"), LocalStorage(tmp_path / "dst")
    source.save("me.jpg", b"j", "image/jpeg")
    with pytest.raises(RuntimeError, match="missing"):
        copy_files(source, target, ["me.jpg", "cv.pdf"])
    source.save("cv.pdf", b"p", "application/pdf")
    assert copy_files(source, target, ["me.jpg", "cv.pdf"]) == ["me.jpg", "cv.pdf"]


# --- sync freshness --------------------------------------------------------------------------------

def test_staleness_handles_naive_and_aware_timestamps(tmp_path: Path) -> None:
    engine = seeded(tmp_path / "a.db")
    now = datetime(2026, 1, 1, 7, tzinfo=UTC)
    with Session(engine) as session:
        assert is_stale(session, "leetcode", timedelta(hours=6), now)  # never synced
        assert is_stale(session, "github", timedelta(hours=6), now)  # 7 hours old
        assert not is_stale(session, "github", timedelta(hours=8), now)
        state = session.get(IntegrationState, "github")
        state.last_success_at = datetime(2026, 1, 1, 6, 30)  # naive, as SQLite returns it  # type: ignore[union-attr]
        assert not is_stale(session, "github", timedelta(hours=6), now)


def test_dates_survive_json_round_trip() -> None:
    from app.datatransfer import from_json, to_json

    rows = {"achievements": [{"id": 1, "title": "x", "date": date(2026, 11, 1), "created_at": datetime(2026, 1, 1, tzinfo=UTC)}]}
    back = from_json(json.loads(json.dumps(to_json(rows))))
    assert back["achievements"][0]["date"] == date(2026, 11, 1)
    assert back["achievements"][0]["created_at"] == datetime(2026, 1, 1, tzinfo=UTC)
