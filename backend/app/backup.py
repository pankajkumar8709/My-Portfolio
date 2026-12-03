"""Back up or restore all content (database rows and uploaded files) as one .tar.gz archive.

    python -m app.backup create [--output PATH]
    python -m app.backup restore PATH --yes

Works with SQLite and Postgres and with local or Supabase file storage, using the DATABASE_URL and
SUPABASE_* settings of the environment it runs in. The archive contains `data.json` (every table),
`meta.json` (schema revision, row counts) and `files/` (every stored upload).

Restoring replaces all content. The target database must be on the same schema revision as the backup
(run `alembic upgrade head` first).
"""
import argparse
import json
import sys
import tarfile
import tempfile
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path

from app.core.db import engine
from app.datatransfer import alembic_revision, from_json, read_rows, row_counts, to_json, write_rows
from app.services.storage import LocalStorage, Storage, get_storage
from app.services.uploads import content_type_for

FORMAT = 2


def default_output() -> Path:
    return Path("backups") / f"portfolio-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.tar.gz"


def _add_bytes(archive: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mtime = int(datetime.now(UTC).timestamp())
    archive.addfile(info, BytesIO(data))


def create(output: Path, storage: Storage | None = None) -> Path:
    storage = storage or get_storage()
    rows = to_json(read_rows(engine))
    names = storage.list_names()
    meta = {"format": FORMAT, "revision": alembic_revision(engine), "created_at": datetime.now(UTC).isoformat(),
            "rows": {name: len(items) for name, items in rows.items()}, "files": len(names)}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "w:gz") as archive:
        _add_bytes(archive, "meta.json", json.dumps(meta, indent=2).encode())
        _add_bytes(archive, "data.json", json.dumps(rows, ensure_ascii=False).encode())
        for name in names:
            data = storage.read(name)
            if data is not None:
                _add_bytes(archive, f"files/{name}", data)
    return output


def restore(archive_path: Path, storage: Storage | None = None) -> dict[str, int]:
    storage = storage or get_storage()
    with tempfile.TemporaryDirectory() as scratch, tarfile.open(archive_path, "r:gz") as archive:
        # The "data" filter refuses absolute paths, links outside the folder and special files.
        archive.extractall(scratch, filter="data")
        folder = Path(scratch)
        if not (folder / "data.json").is_file() or not (folder / "meta.json").is_file():
            raise SystemExit(f"{archive_path} is not a portfolio backup (format {FORMAT}).")
        meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        current = alembic_revision(engine)
        if meta.get("revision") != current:
            raise SystemExit(f"Schema mismatch: backup is at {meta.get('revision')}, database is at {current}. "
                             "Run `alembic upgrade head` (or restore into a matching version).")
        rows = from_json(json.loads((folder / "data.json").read_text(encoding="utf-8")))
        written = write_rows(engine, rows, replace=True)
        files = LocalStorage(folder / "files")
        for name in files.list_names():
            data = files.read(name)
            if data is not None:
                storage.save(name, data, content_type_for(name))
    return written


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.backup", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("create", help="write a backup archive")
    make.add_argument("--output", type=Path, help="archive path (default: backups/portfolio-<time>.tar.gz)")
    load = commands.add_parser("restore", help="replace all content with an archive")
    load.add_argument("archive", type=Path)
    load.add_argument("--yes", action="store_true", help="confirm that current content will be replaced")
    args = parser.parse_args(argv)

    if args.command == "create":
        path = create(args.output or default_output())
        print(f"{path}  ({sum(row_counts(engine).values())} rows)")
    else:
        if not args.yes:
            sys.exit("Restoring replaces all current content. Re-run with --yes to confirm.")
        written = restore(args.archive)
        print(f"Restored {sum(written.values())} rows from {args.archive}.")


if __name__ == "__main__":
    main()
