# Tasks

## 1. PostgreSQL schema and migrations

- [x] 1.1 Extract the current PostgreSQL ledger DDL into the first ordered SQL migration and add a checksum-tracked migration runner with an advisory lock; verify a fresh database records the migration and a second run reports no changes.
- [x] 1.2 Add the pgvector extension, versioned evidence/revision/passage schema, settled-case linkage, and separate ledger-writer and retrieval-reader privileges; verify migrations grant only the required table permissions.
- [x] 1.3 Add migration tests against PostgreSQL for fresh install, repeat execution, checksum mismatch rejection, and rollback after a failed migration; document the migration command and expected version output.

## 2. Durable and idempotent paper ledger

- [x] 2.1 Require PostgreSQL for the Compose operational command while preserving the existing SQLite test path and CLI contract; verify missing PostgreSQL configuration fails before creating any database or event.
- [x] 2.2 Make concurrent same-ID submissions resolve to the committed result after a unique-key race, while rejecting changed inputs and duplicate economic event keys; verify both behaviors with PostgreSQL concurrency tests.
- [x] 2.3 Add PostgreSQL tests for exact INR accounting, insufficient funds, transaction rollback, restart persistence, stable event keys, and retry after interruption; verify the existing SQLite suite and run-example CLI still pass.
- [x] 2.4 Document the paper-run command and machine-readable result fields; verify the documented fictional run produces INR 99,996, zero shares, gross INR 20, fees INR 24, net INR -4, and exactly two events.

## 3. Dated evidence retrieval

- [x] 3.1 Add fictional Markdown fixtures with stable IDs, approved and draft states, restricted access, original/corrected revisions, receipt/availability timestamps, and settled/unsettled cases; verify fixture contents contain no personal or external market data.
- [x] 3.2 Implement a deterministic fixture loader and read-only retrieval connection using the retrieval role; verify loading twice is idempotent and the retrieval role cannot write ledger or evidence rows.
- [x] 3.3 Implement issuer, horizon, exact evidence-ID, cutoff, access, approval, revision, settlement, and vector-version filters before PostgreSQL full-text and synthetic-vector ranking, then combine eligible ranks; verify each filter and the 09:00 IST matrix without model/network calls.
- [x] 3.4 Return evidence IDs, passages, issuer, horizon, vector version, and provenance metadata; document text-only, vector, and exact-ID commands and verify every result traces to its eligible fixture revision.

## 4. Compose packaging, recovery, and release evidence

- [x] 4.1 Add pinned Python/runtime dependencies, worker and pgvector database images, private Compose networking, health checks, persistent storage, local-only secret mounts, and a restricted Docker build context; verify Compose configuration has no published ports, scheduler, API listener, secrets, private notes, datasets, or Git history in the image.
- [x] 4.2 Add documented backup and separate-target restore commands; verify a PostgreSQL backup restores into a different disposable database with matching balances and event IDs, then an identical retry adds no events.
- [x] 4.3 Update deployment documentation with build, migrate, paper-run, retrieval, test, backup, restore, and stop commands; verify each command is consistent with the Compose manifest and preserves the baseline guide.
- [x] 4.4 Run the baseline checks and complete D1 acceptance matrix on the exact WSL Compose stack; record observed commands, outputs, skipped or blocked checks, base SHA, branch, changed paths, and final status in a new handoff report.
