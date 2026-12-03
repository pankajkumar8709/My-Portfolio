"""Back up or restore the database and uploaded files as one .tar.gz archive.

    python -m app.backup create [--output PATH]   # safe while the app is running
    python -m app.backup restore PATH --yes       # stop the app first; replaces current data

The database is copied with SQLite's online backup API, so the snapshot is consistent even while
the site is serving requests. Database rows reference files in the uploads folder, so both are
always saved and restored together.
"""
import argparse
import shutil
import sqlite3
import sys
import tarfile
import tempfile
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import get_settings

DB_NAME = "portfolio.db"
UPLOADS_NAME = "uploads"


def database_file() -> Path:
    url = get_settings().database_url
    if not url.startswith("sqlite:///"):
        raise SystemExit("Backups support SQLite databases only.")
    return Path(url.removeprefix("sqlite:///"))


def default_output() -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return database_file().parent / "backups" / f"portfolio-{stamp}.tar.gz"


def create(output: Path) -> Path:
    source = database_file()
    if not source.is_file():
        raise SystemExit(f"Database not found: {source}")
    uploads = get_settings().upload_path
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        snapshot = Path(scratch) / DB_NAME
        with closing(sqlite3.connect(source)) as live, closing(sqlite3.connect(snapshot)) as copy:
            live.backup(copy)
        with tarfile.open(output, "w:gz") as archive:
            archive.add(snapshot, arcname=DB_NAME)
            if uploads.is_dir():
                archive.add(uploads, arcname=UPLOADS_NAME,
                            filter=lambda info: None if info.name.endswith(".gitkeep") else info)
    return output


def restore(archive_path: Path) -> None:
    target_db = database_file()
    uploads = get_settings().upload_path
    with tempfile.TemporaryDirectory() as scratch, tarfile.open(archive_path, "r:gz") as archive:
        names = archive.getnames()
        if DB_NAME not in names:
            raise SystemExit(f"{archive_path} is not a portfolio backup (no {DB_NAME}).")
        # The "data" filter refuses absolute paths, links outside the folder and special files.
        archive.extractall(scratch, filter="data")
        extracted = Path(scratch)
        with closing(sqlite3.connect(extracted / DB_NAME)) as check:
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise SystemExit("The database in this backup failed SQLite's integrity check.")

        target_db.parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("-wal", "-shm"):
            Path(f"{target_db}{suffix}").unlink(missing_ok=True)
        shutil.copyfile(extracted / DB_NAME, target_db)

        restored_uploads = extracted / UPLOADS_NAME
        uploads.mkdir(parents=True, exist_ok=True)
        for item in uploads.iterdir():
            if item.is_file() and item.name != ".gitkeep":
                item.unlink()
        if restored_uploads.is_dir():
            for item in restored_uploads.iterdir():
                if item.is_file():
                    shutil.copyfile(item, uploads / item.name)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.backup", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("create", help="write a backup archive")
    make.add_argument("--output", type=Path, help="archive path (default: <database folder>/backups/...)")
    load = commands.add_parser("restore", help="replace the database and uploads with an archive")
    load.add_argument("archive", type=Path)
    load.add_argument("--yes", action="store_true", help="confirm that current data will be replaced")
    args = parser.parse_args(argv)

    if args.command == "create":
        print(create(args.output or default_output()))
    else:
        if not args.yes:
            sys.exit("Restoring replaces the current database and uploads. Stop the app, then re-run with --yes.")
        restore(args.archive)
        print(f"Restored {args.archive}. Run `alembic upgrade head` (the container does this on start).")


if __name__ == "__main__":
    main()
