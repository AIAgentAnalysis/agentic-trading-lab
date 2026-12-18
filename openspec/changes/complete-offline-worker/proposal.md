# Proposal

## Why

The Milestone 1 simulator already produces deterministic paper-ledger events, but deployment still defaults to an in-memory SQLite test store and has no tested PostgreSQL recovery or dated evidence retrieval path. D1 makes that existing worker reproducible and recoverable before any historical replay, scheduler, market feed, or model integration is added.

## What Changes

- Package the existing Python worker with one private PostgreSQL service that enables pgvector, uses persistent storage, and starts through a small Docker Compose deployment.
- Replace runtime schema creation with ordered, versioned migrations while preserving the current CLI and optional FastAPI contract; require PostgreSQL in the deployed worker and keep SQLite restricted to isolated tests.
- Make PostgreSQL run submission atomic under retries and concurrent requests, retain stable economic event keys, and prove rollback, interruption/restart, backup, and restore behavior.
- Add a read-only retrieval path for fictional Markdown evidence with PostgreSQL full-text and synthetic-vector search. Apply access, approval, revision, availability, cutoff, and settlement filters before ranking; return evidence IDs and passages without a language model.
- Document build, migration, paper-run, retrieval, backup, restore, and stop commands. Keep the Compose network private, the worker offline after build, and all secrets, private notes, local datasets, and Git history outside the image and build context.

## Capabilities

### New Capabilities

- `paper-ledger`: PostgreSQL-backed, paper-only accounting and recoverable run execution.
- `dated-retrieval`: permission-filtered, point-in-time retrieval of approved notes and settled cases.

### Modified Capabilities

None. The existing `offline-starter` behavior remains the browser-only guide contract.

## Impact

Extends `storage.py`, `service.py`, and the CLI; adds migration and retrieval modules, Dockerfile, Compose configuration, fictional fixtures, and D1 tests; updates packaging and deployment instructions. The existing HTTP contract remains optional and no HTTP service, public endpoint, scheduler, market feed, broker integration, order path, or model call is enabled in D1.
