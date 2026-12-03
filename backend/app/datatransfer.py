"""Copy content between databases and file stores, independent of SQLite or Postgres.

Used by `app.backup` (archive and restore) and `app.migrate_to_supabase` (one-time move to Supabase).
Rows are read and written through the SQLAlchemy table definitions, so booleans, dates and JSON columns
convert correctly between SQLite and Postgres. Primary keys are kept, then Postgres ID sequences are
moved past the highest copied ID so new rows do not collide.
"""
from collections.abc import Iterable
from datetime import date, datetime
from typing import Any

from sqlalchemy import Connection, Date, DateTime, Engine, Integer, Table, delete, func, insert, inspect, select, text

import app.models  # noqa: F401  (registers every table on Base.metadata)
from app.core.db import Base
from app.services.storage import Storage
from app.services.uploads import content_type_for

Rows = dict[str, list[dict[str, Any]]]


def tables() -> list[Table]:
    """Every application table, parents before children (foreign-key order)."""
    return list(Base.metadata.sorted_tables)


def alembic_revision(engine: Engine) -> str | None:
    if not inspect(engine).has_table("alembic_version"):
        return None
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar()


def read_rows(engine: Engine) -> Rows:
    with engine.connect() as connection:
        return {table.name: [dict(row._mapping) for row in connection.execute(select(table))] for table in tables()}


def to_json(rows: Rows) -> Rows:
    def convert(value: Any) -> Any:
        return value.isoformat() if isinstance(value, date | datetime) else value
    return {name: [{key: convert(value) for key, value in row.items()} for row in items] for name, items in rows.items()}


def from_json(rows: Rows) -> Rows:
    """Turn ISO date strings from a JSON backup back into Python dates for Date/DateTime columns."""
    result: Rows = {}
    for table in tables():
        converters = {}
        for column in table.columns:
            if isinstance(column.type, DateTime):
                converters[column.name] = datetime.fromisoformat
            elif isinstance(column.type, Date):
                converters[column.name] = date.fromisoformat
        result[table.name] = [
            {key: (converters[key](value) if key in converters and isinstance(value, str) else value) for key, value in row.items()}
            for row in rows.get(table.name, [])
        ]
    return result


def row_counts(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {table.name: connection.execute(select(func.count()).select_from(table)).scalar_one() for table in tables()}


def _reset_sequences(connection: Connection) -> None:
    if connection.dialect.name != "postgresql":
        return
    for table in tables():
        keys = list(table.primary_key.columns)
        if len(keys) == 1 and isinstance(keys[0].type, Integer):
            column = keys[0].name
            connection.execute(
                text(f'SELECT setval(pg_get_serial_sequence(:table, :column), '
                     f'COALESCE((SELECT MAX("{column}") FROM "{table.name}"), 0) + 1, false)'),
                {"table": table.name, "column": column},
            )


def write_rows(engine: Engine, rows: Rows, *, replace: bool) -> dict[str, int]:
    """Insert `rows` into `engine` in one transaction.

    Refuses to touch a database that already has content unless `replace` is True, in which case
    every application table is emptied first. Returns the number of rows written per table.
    """
    existing = {name: count for name, count in row_counts(engine).items() if count}
    if existing and not replace:
        raise RuntimeError(f"The target database already has data ({existing}). Re-run with --replace to overwrite it.")
    written: dict[str, int] = {}
    with engine.begin() as connection:
        for table in reversed(tables()):
            connection.execute(delete(table))
        for table in tables():
            items = rows.get(table.name, [])
            known = {column.name for column in table.columns}
            items = [{key: value for key, value in row.items() if key in known} for row in items]
            if items:
                connection.execute(insert(table), items)
            written[table.name] = len(items)
        _reset_sequences(connection)
    return written


def copy_files(source: Storage, target: Storage, names: Iterable[str] | None = None) -> list[str]:
    """Copy files from one store to another. Returns the names copied; raises if a listed file is missing."""
    copied = []
    for name in names if names is not None else source.list_names():
        data = source.read(name)
        if data is None:
            raise RuntimeError(f"File {name} is missing from the source store")
        target.save(name, data, content_type_for(name))
        copied.append(name)
    return copied


def referenced_files(rows: Rows) -> set[str]:
    """File names referenced as /uploads/<name> anywhere in the content."""
    found: set[str] = set()

    def scan(value: Any) -> None:
        if isinstance(value, str) and value.startswith("/uploads/"):
            found.add(value.removeprefix("/uploads/"))
        elif isinstance(value, list):
            for item in value:
                scan(item)

    for items in rows.values():
        for row in items:
            for value in row.values():
                scan(value)
    return found
