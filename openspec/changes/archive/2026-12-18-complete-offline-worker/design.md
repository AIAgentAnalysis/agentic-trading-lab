# Design

## Context

See proposal.md for the change motivation and the capability specs for observable behavior. The baseline package already has a deterministic Decimal-based simulator, a SQLite exercise store, a PostgreSQL store with inline schema creation, a CLI, and an optional FastAPI contract. The Compose release must remain a manually invoked, offline-capable paper worker.

## Goals / Non-Goals

**Goals:**

- Extend existing modules and preserve the existing CLI and optional API contract.
- Make fresh PostgreSQL deployments reproducible and upgrades ordered.
- Make duplicate and concurrent submissions safe at the database transaction boundary.
- Keep evidence retrieval read-only and database-permission separated from paper ledger writes.
- Run the same fictional examples in local tests and the worker image.

**Non-Goals:**

- Add a scheduler, HTTP listener, model call, embedding service, real market data, broker or order path.
- Index a user's Obsidian vault or package private data into the image.
- Convert SQLite into a second operational ledger.

## Decisions

1. **Use a one-shot worker and one private database service.** Compose defines the Python worker image and a pgvector-enabled PostgreSQL service on a private network. The worker waits for database health and is invoked manually for migrations, paper runs, or retrieval. It publishes no ports and has no restart loop or scheduler. This follows the D1 boundary and avoids making the optional FastAPI contract an accidental service. A single long-running web process would create an unnecessary public-facing surface.

2. **Move the existing PostgreSQL DDL into numbered SQL migrations.** A migration runner creates a migration ledger, obtains a PostgreSQL advisory lock, applies unapplied files in order in transactions, and records each file's checksum. Reapplying the same migration is a no-op; an applied file whose checksum changed fails clearly. The first migration captures the existing ledger schema, followed by retrieval tables, pgvector, and role grants. SQLite keeps its isolated test schema. Inline production schema initialization is removed. This preserves the current data model while making deployment history auditable.

3. **Keep run idempotency enforced by PostgreSQL.** Retain the run ID primary key and stable economic-event unique key. Compute and validate the deterministic result before the transaction; insert the run, events, checkpoints, and related records in one transaction. When a concurrent duplicate loses a unique-key race, roll back and reload the committed run: return it only if its canonical input hash matches; otherwise raise the existing conflict error. Do not rely on the service's current pre-read check for concurrency safety.

4. **Use distinct database roles for ledger and retrieval.** A migration/admin connection owns the schema. The paper command connects as a ledger role with only the required ledger write permissions. Retrieval connects as a separate read-only role, and executes a read-only transaction. Compose secrets are mounted from ignored local files; passwords and DSNs are never tracked or printed. This keeps the boundary enforceable by PostgreSQL rather than only by CLI convention.

5. **Store fictional evidence and settled cases in PostgreSQL.** Add versioned document and passage records with stable evidence IDs, issuer, trading horizon, role/access metadata, approval state, publication/receipt/availability timestamps, revision relationships, and optional settlement linkage. Convert fixture Markdown into this schema using a small deterministic loader; do not read from a user's vault. Store a tsvector and a fixed-dimension vector with an explicit synthetic vector-space version. D1 fixture vectors are hand-authored; production does not generate embeddings. Apply issuer, horizon, exact-ID and eligibility filters in SQL before full-text or pgvector ranking, then merge ranks with reciprocal rank fusion. Return passages and provenance, never generated prose.

6. **Keep packaging and data boundaries explicit.** Pin the Python base image, database image, and runtime dependencies. Limit the Docker build context with an allow-list-oriented .dockerignore; include package source, migration SQL, and fictional fixtures only. Keep local environment/secrets, Git history, reports, private notes, and datasets outside the image and context. Build once; worker commands make no network calls afterward.

7. **Keep backup and restore operator-driven.** Use PostgreSQL's logical custom-format dump and restore utilities from the database container. Backups are written to a host path outside the checkout. Acceptance restores into a separate disposable Compose project/database, verifies balances and event IDs, then retries the same run. Never restore over the source database or remove its volume.

## Risks / Trade-offs

- [A migration may be changed after deployment] -> Store and verify checksums; fail before applying further migrations.
- [Concurrent submissions can pass the service pre-read together] -> Treat unique constraints and transaction recovery as authoritative; test with real PostgreSQL.
- [A retrieval SQL path may rank a document before checking eligibility] -> Put every permission, approval, revision, time, and settlement predicate in the candidate query before ranking, and test adversarial fixtures.
- [A Compose secret can be absent or misconfigured] -> Validate secret files before startup and return a clear error without logging their values.
- [Pinned image tags may become unavailable on a different architecture] -> Document supported architecture and test the exact pinned images on the target WSL2 host before reporting acceptance.
- [Restoring the wrong target could replace useful data] -> Use a separate disposable project/database and explicit restore commands; never use volume deletion as rollback.

## Migration Plan

1. Build the worker image and pull the pinned database image.
2. Start only the D1 database service and wait for its health check.
3. Run ordered migrations with the admin credential; verify the applied version and role grants.
4. Load only the fictional fixtures, then run the existing CLI example twice using one run ID.
5. Run the real-PostgreSQL retry, concurrency, rollback, retrieval, restart, backup, and separate-target restore checks.
6. Stop only the D1 test services started for verification. Keep the persistent volume intact unless it is a disposable test project explicitly being removed.

Rollback stops the D1 worker and database without deleting the volume. If a migration or acceptance check fails, retain the branch and database volume for diagnosis. Do not downgrade schema or restore over the source database; a corrected forward migration is required.

