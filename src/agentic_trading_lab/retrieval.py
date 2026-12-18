"""Deterministic local Markdown loading and point-in-time PostgreSQL retrieval."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from hashlib import sha256
import json
from pathlib import Path
from typing import Sequence
from zoneinfo import ZoneInfo


SYNTHETIC_VECTOR_VERSION = "d1-synthetic-v1"


class EvidenceFixtureError(ValueError):
    """Raised when a fictional evidence fixture is malformed or changed."""


def _read_fixture(path: Path, root: Path) -> tuple[dict[str, object], str, str]:
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    if not text.startswith("---\n"):
        raise EvidenceFixtureError(f"{path.name} is missing its JSON metadata header.")
    try:
        _, metadata_text, body = text.split("---\n", 2)
        metadata, markdown = metadata_text, body
        metadata = json.loads(metadata)
    except (ValueError, json.JSONDecodeError) as exc:
        raise EvidenceFixtureError(f"{path.name} has invalid JSON metadata.") from exc
    if not isinstance(metadata, dict):
        raise EvidenceFixtureError(f"{path.name} metadata must be an object.")
    passage = markdown.strip()
    if not passage:
        raise EvidenceFixtureError(f"{path.name} has no Markdown passage.")
    return metadata, passage, sha256(raw).hexdigest()


def load_markdown_fixtures(admin_dsn: str, fixture_dir: Path) -> int:
    """Load only the supplied fictional fixture directory; refuse changed revisions."""
    import psycopg

    paths = sorted(fixture_dir.glob("*.md"))
    if not paths:
        raise EvidenceFixtureError(f"No Markdown fixtures found in {fixture_dir}.")
    records = [(_read_fixture(path, fixture_dir), path) for path in paths]
    records.sort(key=lambda item: str(item[0][0]["published_at"]))
    loaded = 0
    with psycopg.connect(admin_dsn) as conn:
        with conn.cursor() as cur:
            for (metadata, passage, digest), path in records:
                required = (
                    "evidence_id", "revision_id", "passage_id", "title", "publication_status",
                    "access_roles", "published_at", "received_at", "available_from",
                    "evidence_type", "issuer_id", "trading_horizon", "synthetic_vector",
                    "vector_version",
                )
                missing = [key for key in required if key not in metadata]
                if missing:
                    raise EvidenceFixtureError(f"{path.name} is missing fields: {', '.join(missing)}")
                vector = metadata["synthetic_vector"]
                if not isinstance(vector, list) or len(vector) != 3:
                    raise EvidenceFixtureError(f"{path.name} must contain a three-value synthetic vector.")
                source_path = path.relative_to(fixture_dir).as_posix()
                cur.execute(
                    """
                    INSERT INTO evidence_documents (
                        revision_id, evidence_id, supersedes_revision_id, source_path, title,
                        publication_status, access_roles, published_at, received_at, available_from,
                        evidence_type, settlement_status, settled_at, document_sha256,
                        issuer_id, trading_horizon
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (revision_id) DO NOTHING
                    """,
                    (
                        metadata["revision_id"], metadata["evidence_id"],
                        metadata.get("supersedes_revision_id"), source_path, metadata["title"],
                        metadata["publication_status"], metadata["access_roles"],
                        metadata["published_at"], metadata["received_at"], metadata["available_from"],
                        metadata["evidence_type"], metadata.get("settlement_status"),
                        metadata.get("settled_at"), digest, metadata["issuer_id"],
                        metadata["trading_horizon"],
                    ),
                )
                cur.execute(
                    "SELECT document_sha256 FROM evidence_documents WHERE revision_id = %s",
                    (metadata["revision_id"],),
                )
                existing_hash = str(cur.fetchone()[0]).strip()
                if existing_hash != digest:
                    raise EvidenceFixtureError(
                        f"Fixture revision {metadata['revision_id']} changed after it was loaded."
                    )
                vector_value = "[" + ",".join(str(float(value)) for value in vector) + "]"
                heading = passage.splitlines()[0].removeprefix("#").strip()
                cur.execute(
                    """
                    INSERT INTO evidence_passages (
                        passage_id, revision_id, heading, passage, synthetic_embedding, vector_version
                    ) VALUES (%s, %s, %s, %s, %s::vector, %s)
                    ON CONFLICT (passage_id) DO NOTHING
                    """,
                    (
                        metadata["passage_id"], metadata["revision_id"], heading, passage,
                        vector_value, metadata["vector_version"],
                    ),
                )
                cur.execute(
                    "SELECT revision_id, passage FROM evidence_passages WHERE passage_id = %s",
                    (metadata["passage_id"],),
                )
                existing = cur.fetchone()
                if existing is None or existing[0] != metadata["revision_id"] or existing[1] != passage:
                    raise EvidenceFixtureError(
                        f"Fixture passage {metadata['passage_id']} conflicts with loaded evidence."
                    )
                loaded += 1
    return loaded


_BASE_FILTERS = """
WITH eligible_documents AS MATERIALIZED (
    SELECT d.*
    FROM evidence_documents AS d
    WHERE d.publication_status = 'approved'
      AND (cardinality(d.access_roles) = 0 OR %s = ANY(d.access_roles))
      AND d.issuer_id = %s
      AND d.trading_horizon = %s
      AND (%s::text IS NULL OR d.evidence_id = %s)
      AND d.published_at < %s
      AND d.received_at < %s
      AND d.available_from < %s
      AND (
          d.evidence_type = 'note'
          OR (
              d.evidence_type = 'settled_case'
              AND d.settlement_status = 'settled'
              AND d.settled_at < %s
          )
      )
),
active_documents AS MATERIALIZED (
    SELECT d.*
    FROM eligible_documents AS d
    WHERE NOT EXISTS (
        SELECT 1
        FROM eligible_documents AS newer
        WHERE newer.evidence_id = d.evidence_id
          AND newer.supersedes_revision_id = d.revision_id
    )
),
eligible_passages AS MATERIALIZED (
    SELECT
        p.passage_id, d.evidence_id, d.revision_id, d.source_path, d.title,
        p.heading, p.passage, d.published_at, d.received_at, d.available_from,
        d.issuer_id, d.trading_horizon, p.vector_version,
        p.search_vector, p.synthetic_embedding
    FROM active_documents AS d
    JOIN evidence_passages AS p ON p.revision_id = d.revision_id
)
"""


def session_cutoff_ist(session: str, cutoff_ist: str) -> datetime:
    """Combine an ISO market session and local cutoff in Asia/Kolkata."""
    try:
        session_date = date.fromisoformat(session)
        cutoff_time = time.fromisoformat(cutoff_ist)
    except ValueError as exc:
        raise ValueError("Session must be YYYY-MM-DD and cutoff must be a valid local time.") from exc
    if cutoff_time.tzinfo is not None:
        raise ValueError("cutoff_ist must be a local clock time without a timezone suffix.")
    return datetime.combine(session_date, cutoff_time, tzinfo=ZoneInfo("Asia/Kolkata"))


def _timestamp(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("The as-of cutoff must include a timezone, such as +05:30.")
    return value.astimezone(timezone.utc)


def _vector_literal(vector: Sequence[float] | None) -> str | None:
    if vector is None:
        return None
    if len(vector) != 3:
        raise ValueError("D1 synthetic vectors must have exactly three values.")
    values = [float(value) for value in vector]
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def search_evidence(
    reader_dsn: str,
    query: str,
    as_of: datetime,
    *,
    issuer_id: str,
    trading_horizon: str,
    role: str = "paper_analyst",
    evidence_id: str | None = None,
    vector: Sequence[float] | None = None,
    limit: int = 10,
) -> list[dict[str, object]]:
    """Search eligible local evidence with PostgreSQL full-text and optional pgvector."""
    import psycopg

    if not query.strip():
        raise ValueError("Search query cannot be empty.")
    if not 1 <= limit <= 100:
        raise ValueError("Result limit must be between 1 and 100.")
    cutoff = _timestamp(as_of)
    vector_value = _vector_literal(vector)
    common = (
        role, issuer_id, trading_horizon, evidence_id, evidence_id,
        cutoff, cutoff, cutoff, cutoff,
    )
    text_rows = []
    vector_rows = []
    select_columns = """
        p.passage_id, p.evidence_id, p.revision_id, p.source_path, p.title,
        p.heading, p.passage, p.published_at, p.received_at, p.available_from,
        p.issuer_id, p.trading_horizon, p.vector_version
    """
    with psycopg.connect(reader_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(
                _BASE_FILTERS
                + f"""
                SELECT {select_columns}, ts_rank(p.search_vector, plainto_tsquery('english', %s)) AS score
                FROM eligible_passages AS p
                WHERE p.search_vector @@ plainto_tsquery('english', %s)
                ORDER BY score DESC, p.passage_id
                LIMIT %s
                """,
                (*common, query, query, limit),
            )
            text_rows = cur.fetchall()
            if vector_value is not None:
                cur.execute(
                    _BASE_FILTERS
                    + f"""
                    SELECT {select_columns}
                    FROM eligible_passages AS p
                    WHERE p.vector_version = %s
                    ORDER BY p.synthetic_embedding <=> %s::vector, p.passage_id
                    LIMIT %s
                    """,
                    (*common, SYNTHETIC_VECTOR_VERSION, vector_value, limit),
                )
                vector_rows = cur.fetchall()

    # Reciprocal-rank fusion keeps scores from the two engines comparable.
    merged: dict[str, dict[str, object]] = {}
    for rank, row in enumerate(text_rows, start=1):
        merged[row[0]] = {
            "passage_id": row[0], "evidence_id": row[1], "revision_id": row[2],
            "source_path": row[3], "title": row[4], "heading": row[5], "passage": row[6],
            "published_at": row[7].isoformat(), "received_at": row[8].isoformat(),
            "available_from": row[9].isoformat(), "issuer_id": row[10],
            "trading_horizon": row[11], "vector_version": row[12],
            "text_rank": rank, "vector_rank": None, "score": 1.0 / (60 + rank),
        }
    for rank, row in enumerate(vector_rows, start=1):
        entry = merged.setdefault(
            row[0],
            {
                "passage_id": row[0], "evidence_id": row[1], "revision_id": row[2],
                "source_path": row[3], "title": row[4], "heading": row[5], "passage": row[6],
                "published_at": row[7].isoformat(), "received_at": row[8].isoformat(),
                "available_from": row[9].isoformat(), "issuer_id": row[10],
                "trading_horizon": row[11], "vector_version": row[12],
                "text_rank": None, "vector_rank": None, "score": 0.0,
            },
        )
        entry["vector_rank"] = rank
        entry["score"] = float(entry["score"]) + 1.0 / (60 + rank)
    return sorted(merged.values(), key=lambda row: (-float(row["score"]), str(row["passage_id"])))[:limit]
