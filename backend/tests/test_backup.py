import sqlite3
import tarfile
from pathlib import Path

import pytest

from app import backup
from app.core.config import get_settings


@pytest.fixture
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    database = tmp_path / "data" / "portfolio.db"
    database.parent.mkdir()
    with sqlite3.connect(database) as connection:
        connection.execute("create table notes (body text)")
        connection.execute("insert into notes values ('original')")
    connection.close()
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    (uploads / "cover.png").write_bytes(b"png-bytes")
    monkeypatch.setattr(get_settings(), "database_url", f"sqlite:///{database.as_posix()}")
    monkeypatch.setattr(get_settings(), "upload_dir", str(uploads))
    return tmp_path


def rows(database: Path) -> list[str]:
    with sqlite3.connect(database) as connection:
        result = [row[0] for row in connection.execute("select body from notes")]
    connection.close()
    return result


def test_create_then_restore_round_trips_database_and_uploads(storage: Path) -> None:
    archive = backup.create(storage / "out" / "backup.tar.gz")
    with tarfile.open(archive) as opened:
        assert set(opened.getnames()) >= {"portfolio.db", "uploads/cover.png"}

    database = storage / "data" / "portfolio.db"
    with sqlite3.connect(database) as connection:
        connection.execute("update notes set body = 'changed'")
    connection.close()
    (storage / "uploads" / "cover.png").unlink()
    (storage / "uploads" / "stray.png").write_bytes(b"x")

    backup.restore(archive)
    assert rows(database) == ["original"]
    assert sorted(path.name for path in (storage / "uploads").iterdir()) == ["cover.png"]


def test_restore_rejects_archives_without_a_database(storage: Path) -> None:
    bogus = storage / "bogus.tar.gz"
    with tarfile.open(bogus, "w:gz") as archive:
        archive.add(storage / "uploads", arcname="uploads")
    with pytest.raises(SystemExit):
        backup.restore(bogus)


def test_restore_needs_confirmation(storage: Path) -> None:
    archive = backup.create(storage / "b.tar.gz")
    with pytest.raises(SystemExit):
        backup.main(["restore", str(archive)])
