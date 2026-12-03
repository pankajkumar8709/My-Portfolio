import json
import tarfile
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from app import backup
from app.core.db import Base, make_engine
from app.models import Achievement, Project
from app.services.storage import LocalStorage

REVISION = "0004_session_version"


def make_db(path: Path, revision: str = REVISION) -> Engine:
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
        connection.execute(text("INSERT INTO alembic_version VALUES (:v)"), {"v": revision})
    return engine


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Engine, LocalStorage]:
    engine = make_db(tmp_path / "portfolio.db")
    with Session(engine) as session:
        session.add(Project(slug="demo", title="Demo", tagline="A demo", features=["fast"], tech_stack=["Python"],
                            screenshots=["/uploads/shot.png"], cover_image="/uploads/cover.png", status="completed",
                            start_date=date(2026, 1, 5), is_featured=True, is_visible=True, sort_order=0))
        session.add(Achievement(title="Prize", category="hackathon", date=date(2026, 11, 1), is_featured=True, is_visible=True, sort_order=0))
        session.commit()
    storage = LocalStorage(tmp_path / "uploads")
    storage.save("cover.png", b"cover-bytes", "image/png")
    storage.save("shot.png", b"shot-bytes", "image/png")
    monkeypatch.setattr(backup, "engine", engine)
    return engine, storage


def test_round_trip_restores_rows_types_and_files(setup: tuple[Engine, LocalStorage], tmp_path: Path) -> None:
    engine, storage = setup
    archive = backup.create(tmp_path / "out" / "b.tar.gz", storage)
    with tarfile.open(archive) as opened:
        names = set(opened.getnames())
        meta = json.loads(opened.extractfile("meta.json").read())  # type: ignore[union-attr]
    assert {"meta.json", "data.json", "files/cover.png", "files/shot.png"} <= names
    assert meta["revision"] == REVISION and meta["rows"]["projects"] == 1

    with Session(engine) as session:
        session.query(Project).delete()
        session.commit()
    storage.delete(["cover.png", "shot.png"])

    written = backup.restore(archive, storage)
    assert written["projects"] == 1 and written["achievements"] == 1
    with Session(engine) as session:
        project = session.scalar(select(Project))
        assert project is not None
        assert project.features == ["fast"] and project.is_featured is True and project.start_date == date(2026, 1, 5)
        assert session.scalar(select(Achievement.date)) == date(2026, 11, 1)
    assert storage.read("cover.png") == b"cover-bytes"


def test_restore_refuses_a_different_schema_revision(setup: tuple[Engine, LocalStorage], tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    _, storage = setup
    archive = backup.create(tmp_path / "b.tar.gz", storage)
    monkeypatch.setattr(backup, "engine", make_db(tmp_path / "other.db", revision="0003_experience"))
    with pytest.raises(SystemExit, match="Schema mismatch"):
        backup.restore(archive, storage)


def test_restore_rejects_foreign_archives(setup: tuple[Engine, LocalStorage], tmp_path: Path) -> None:
    _, storage = setup
    bogus = tmp_path / "bogus.tar.gz"
    with tarfile.open(bogus, "w:gz") as archive:
        archive.add(tmp_path / "uploads", arcname="uploads")
    with pytest.raises(SystemExit, match="not a portfolio backup"):
        backup.restore(bogus, storage)


def test_restore_needs_confirmation(setup: tuple[Engine, LocalStorage], tmp_path: Path) -> None:
    _, storage = setup
    archive = backup.create(tmp_path / "b.tar.gz", storage)
    with pytest.raises(SystemExit):
        backup.main(["restore", str(archive)])
