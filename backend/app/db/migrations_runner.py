from pathlib import Path

from sqlalchemy import text
from app.db.session import engine


MIGRATION_VERSION = "202612140009_first_party_auth"
MIGRATION_FILE = Path(__file__).resolve().parent / "migrations" / f"{MIGRATION_VERSION}.sql"


def run_startup_migrations() -> None:
    """Apply packaged SQL migrations once, safely across concurrent API workers.

    Migrations run inside one PostgreSQL transaction under an advisory lock.
    A failed migration rolls back and prevents the API from starting against a
    partially upgraded schema. No dashboard/SQL-editor step is required.
    """
    if engine is None:
        raise RuntimeError("DATABASE_URL is required; cannot apply database migrations")
    if not MIGRATION_FILE.is_file():
        raise RuntimeError(f"Required database migration is missing: {MIGRATION_FILE.name}")

    sql_script = MIGRATION_FILE.read_text(encoding="utf-8")
    with engine.begin() as connection:
        connection.execute(text("select pg_advisory_xact_lock(hashtext('pataplug_schema_migrations'))"))
        connection.execute(text("""
            create table if not exists public.pataplug_schema_migrations (
                version text primary key,
                applied_at timestamptz not null default now()
            )
        """))
        already_applied = connection.execute(
            text("select 1 from public.pataplug_schema_migrations where version = :version"),
            {"version": MIGRATION_VERSION},
        ).first()
        if already_applied:
            return

        # psycopg accepts a multi-statement SQL script when no bind parameters
        # are supplied. Keep the migration and its ledger insert atomic.
        # SQLAlchemy uses psycopg's pyformat paramstyle even for raw SQL.
        # Escape percent signs so PostgreSQL format() placeholders such as %I
        # and %s inside DO blocks reach PostgreSQL unchanged.
        connection.exec_driver_sql(sql_script.replace("%", "%%"))
        connection.execute(
            text("insert into public.pataplug_schema_migrations(version) values (:version)"),
            {"version": MIGRATION_VERSION},
        )
