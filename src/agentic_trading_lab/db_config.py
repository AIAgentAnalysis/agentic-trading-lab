"""Environment and mounted-secret handling for PostgreSQL connections."""

from __future__ import annotations

import os
from pathlib import Path


def read_secret(env_name: str, *, required: bool = True) -> str | None:
    """Read a value from ENV_NAME_FILE, falling back to ENV_NAME."""
    file_name = os.getenv(f"{env_name}_FILE")
    value = Path(file_name).read_text(encoding="utf-8").strip() if file_name else os.getenv(env_name)
    if required and not value:
        raise RuntimeError(f"Required database secret {env_name}_FILE is missing or empty.")
    return value or None


def connection_dsn(prefix: str, *, required: bool = True) -> str | None:
    """Build a psycopg conninfo string without logging credentials."""
    url = os.getenv(f"{prefix}_URL")
    if not url:
        if required:
            raise RuntimeError(f"Required {prefix}_URL database configuration is missing.")
        return None
    password = read_secret(f"{prefix}_PASSWORD", required=False)
    if password is None:
        return url
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Install the pinned database extra to connect to PostgreSQL.") from exc
    return psycopg.conninfo.make_conninfo(url, password=password)
