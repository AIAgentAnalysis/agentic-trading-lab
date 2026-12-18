"""Ordered, checksum-tracked PostgreSQL schema migrations."""

from __future__ import annotations

from hashlib import sha256
from importlib.resources import files
from pathlib import Path

MIGRATION_LOCK_ID = 684039221


class MigrationError(RuntimeError):
    """Raised when schema history is missing, altered, or cannot be applied."""


def _migration_files(migration_dir: Path | None = None) -> list[tuple[str, str, str]]:
    root = migration_dir or Path(str(files("agentic_trading_lab").joinpath("migrations")))
    result = []
    for path in sorted(root.glob("[0-9][0-9][0-9][0-9]_*.sql")):
        content = path.read_text(encoding="utf-8")
        result.append((path.name, sha256(content.encode("utf-8")).hexdigest(), content))
    if not result:
        raise MigrationError(f"No SQL migrations found under {root}.")
    return result


def _ensure_login_role(cur, role_name: str, password: str | None) -> None:
    from psycopg import sql

    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role_name,))
    exists = cur.fetchone() is not None
    statement = "ALTER ROLE" if exists else "CREATE ROLE"
    if password is None:
        cur.execute(sql.SQL("{} {} LOGIN").format(sql.SQL(statement), sql.Identifier(role_name)))
        return
    cur.execute(
        sql.SQL("{} {} LOGIN PASSWORD {}").format(
            sql.SQL(statement), sql.Identifier(role_name), sql.Literal(password)
        )
    )


def migrate_database(
    admin_dsn: str,
    *,
    ledger_password: str,
    retrieval_password: str,
    vault_index_password: str | None = None,
    dashboard_password: str | None = None,
    mlflow_password: str | None = None,
    migration_dir: Path | None = None,
) -> list[str]:
    import psycopg

    migrations = _migration_files(migration_dir)
    applied_now: list[str] = []
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_lock(%s)", (MIGRATION_LOCK_ID,))
            try:
                _ensure_login_role(cur, "d1_ledger_login", ledger_password)
                _ensure_login_role(cur, "d1_retrieval_login", retrieval_password)
                _ensure_login_role(cur, "d1_vault_index_login", vault_index_password)
                _ensure_login_role(cur, "d1_dashboard_login", dashboard_password)
                _ensure_login_role(cur, "d1_mlflow_login", mlflow_password)
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS schema_migrations (
                        migration_name TEXT PRIMARY KEY,
                        sha256 TEXT NOT NULL,
                        applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
                cur.execute("SELECT migration_name, sha256 FROM schema_migrations")
                applied = dict(cur.fetchall())
                for name, digest, contents in migrations:
                    old_digest = applied.get(name)
                    if old_digest is not None:
                        if old_digest != digest:
                            raise MigrationError(
                                f"Applied migration {name} has changed; add a new migration instead."
                            )
                        continue
                    with conn.transaction():
                        with conn.cursor() as migration_cur:
                            migration_cur.execute(contents)
                            migration_cur.execute(
                                "INSERT INTO schema_migrations (migration_name, sha256) VALUES (%s, %s)",
                                (name, digest),
                            )
                    applied_now.append(name)
            finally:
                cur.execute("SELECT pg_advisory_unlock(%s)", (MIGRATION_LOCK_ID,))
    return applied_now


def applied_migrations(admin_dsn: str) -> list[str]:
    import psycopg

    with psycopg.connect(admin_dsn) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT migration_name FROM schema_migrations ORDER BY migration_name"
        )
        return [str(row[0]) for row in cur.fetchall()]
