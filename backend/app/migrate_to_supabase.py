"""One-time move of the local SQLite content and uploads to Supabase Postgres and Supabase Storage.

    python -m app.migrate_to_supabase [--sqlite data/portfolio.db] [--uploads uploads] [--replace]

The target comes from DATABASE_URL, SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (set them in the shell or
in backend/.env). The script:

1. checks the local database is on the latest schema and the target is Postgres with Supabase Storage;
2. creates the target tables (`alembic upgrade head`) and the public `uploads` bucket if missing;
3. uploads every file referenced by the content, then copies every table, keeping IDs;
4. verifies that row counts match and every referenced file exists in the bucket.

The local files are only read, never changed. Without --replace it refuses to overwrite a target that
already has rows (for example placeholder content seeded by a first deploy).
"""
import argparse
import sys
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from alembic import command
from app.core.config import get_settings
from app.core.db import engine as target_engine
from app.core.db import make_engine
from app.datatransfer import alembic_revision, copy_files, read_rows, referenced_files, row_counts, write_rows
from app.services.storage import LocalStorage, SupabaseStorage, get_storage
from app.services.uploads import CONTENT_TYPES, MAX_BYTES

BACKEND = Path(__file__).resolve().parents[1]


def alembic_config() -> Config:
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    return config


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.migrate_to_supabase", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sqlite", type=Path, default=BACKEND / "data" / "portfolio.db", help="local SQLite database")
    parser.add_argument("--uploads", type=Path, default=BACKEND / "uploads", help="local uploads folder")
    parser.add_argument("--replace", action="store_true", help="overwrite existing rows in the target database")
    args = parser.parse_args(argv)

    settings = get_settings()
    if not settings.database_url.startswith("postgresql"):
        sys.exit("DATABASE_URL must be your Supabase Postgres URL (session pooler, port 5432).")
    if not settings.uses_supabase_storage:
        sys.exit("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY for the target storage.")
    if not args.sqlite.is_file():
        sys.exit(f"Local database not found: {args.sqlite}")

    config = alembic_config()
    head = ScriptDirectory.from_config(config).get_current_head()
    source_engine = make_engine(f"sqlite:///{args.sqlite.resolve().as_posix()}")
    source_revision = alembic_revision(source_engine)
    if source_revision != head:
        sys.exit(f"Local database is at {source_revision}, expected {head}. Run `alembic upgrade head` locally first.")

    print(f"1/4  Creating tables in Postgres (alembic upgrade {head}) ...")
    command.upgrade(config, "head")

    storage = get_storage()
    if not isinstance(storage, SupabaseStorage):
        sys.exit("Supabase Storage is not configured.")
    if storage.ensure_bucket(MAX_BYTES, sorted(set(CONTENT_TYPES.values()))):
        print(f"     created public bucket '{storage.bucket}'")

    rows = read_rows(source_engine)
    existing = {name: count for name, count in row_counts(target_engine).items() if count}
    if existing and not args.replace:
        sys.exit(f"The target database already has data ({sum(existing.values())} rows). "
                 "Re-run with --replace to overwrite it with the local content.")
    needed = sorted(referenced_files(rows))
    local = LocalStorage(args.uploads)
    missing = [name for name in needed if local.read(name) is None]
    if missing:
        sys.exit(f"These referenced files are missing from {args.uploads}: {', '.join(missing)}")

    print(f"2/4  Uploading {len(needed)} referenced files to Supabase Storage ...")
    copy_files(local, storage, needed)

    print("3/4  Copying rows ...")
    try:
        written = write_rows(target_engine, rows, replace=args.replace)
    except RuntimeError as error:
        sys.exit(str(error))
    for name, count in written.items():
        print(f"     {name}: {count}")

    print("4/4  Verifying ...")
    source_counts, target_counts = row_counts(source_engine), row_counts(target_engine)
    mismatched = {name: (source_counts[name], target_counts[name]) for name in source_counts if source_counts[name] != target_counts[name]}
    stored = set(storage.list_names())
    absent = [name for name in needed if name not in stored]
    if mismatched or absent:
        sys.exit(f"Verification failed. Row count differences: {mismatched}. Files not in bucket: {absent}")
    print(f"Done: {sum(target_counts.values())} rows and {len(needed)} files are in Supabase.")
    unreferenced = len(local.list_names()) - len(needed)
    if unreferenced > 0:
        print(f"({unreferenced} local files are not referenced by any content and were not uploaded.)")


if __name__ == "__main__":
    main()
