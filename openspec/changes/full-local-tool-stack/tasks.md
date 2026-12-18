# Tasks

**Next: [5.1 only](../../../DEPLOYMENT.md#gateway-check-51).** The numbered
groups describe capabilities, not execution order. After 5.1, request each
task separately: 5.2, 1.3, 4.1, 4.2, 4.3, then 6.1–6.3. P1–P3 were already
tested; 4.2 still needs run-specific evidence links. Follow the
[review](../../../docs/deployment-review.md) and keep each box open until
its acceptance checks pass. Do not archive this change early.

## 1. Python toolchain and Obsidian source

- [x] 1.1 Add hash-checked pinned analysis, workflow, API, and review dependencies to the single worker image; verify the image builds and imports DuckDB, pandas, NumPy, scikit-learn, NetworkX, LangGraph, FastAPI, Streamlit, MLflow client, and Prometheus client.
- [x] 1.2 Implement explicit read-only ingestion for the project WSL vault; verify a repeated index run is idempotent, the source Markdown hash stays unchanged, and paths outside the configured vault are ignored.
- [ ] 1.3 Install or locate the native Obsidian app and open the project vault; verify vault/Example.md is readable and the app works without plugins or an account.

## 2. Database boundaries and worker API

- [x] 2.1 Add additive migrations for MLflow tracking storage, dashboard read-only views, and service roles; verify the ledger writer, retrieval reader, dashboard reader, and experiment service each have only their required privileges.
- [x] 2.2 Add authenticated FastAPI run and status endpoints backed only by PostgreSQL; verify a manual paper run returns its durable status and an identical retry returns the existing result.
- [x] 2.3 Document the API contract and local authentication setup; verify the documented loopback request and status query work as written.

## 3. Workflow services

- [x] 3.1 Add a Compose overlay with profiles, private networks, loopback-only interface bindings, local secrets, persistent volumes, health checks, and conservative memory limits; verify Compose config passes, PostgreSQL has no host-published port, and API/UI ports bind only to loopback.
- [x] 3.2 Add a secured Node-RED flow that starts in safe mode with its timer disabled and calls only the FastAPI worker; verify manual run/status, identical retry, persisted run context, and restart without an automatic run.
- [x] 3.3 Document the workflow startup, manual execution, pause, restart, and stop commands; verify each command against the overlay.

## 4. Experiment review and service monitoring

- [x] 4.1 Deploy MLflow with a separate tracking database role and local persistent artifacts; verify one fictional replay experiment can be recorded and viewed without ledger-write privileges.
- [ ] 4.2 Add a read-only Streamlit paper review using only curated views; verify it displays run balances, costs, and evidence provenance and cannot mutate ledger rows.
- [x] 4.3 Add Prometheus scraping for API health/metrics and provision Grafana with a local read-only dashboard; verify targets are healthy and the Grafana UI is loopback-only.

## 5. Development model gateway

- [ ] 5.1 Verify the [isolated gateway](../../../DEPLOYMENT.md#gateway-check-51) only. In one authorised session record container health, actual loopback mapping, WSL HTTP, native Windows HTTP/UI, scoped resource samples and evidence of no provider credentials or requests. Always confirm shutdown. Only if those checks pass, verify worker independence including isolated fictional PostgreSQL settlement and identical retry. Leave open for missing evidence.
- [ ] 5.2 Document local OmniRoute provider setup; encrypt credentials in its persistent SQLite store with a key from an ignored local secret file, then verify encrypted-at-rest storage, no credential values in Git/logs/worker image, and recovery-key handling.

## 6. Integrated local setup

- [ ] 6.1 Update the deployment guide with service profiles, exact startup order, local URLs, secret initialization, Obsidian source scope, backup/recovery, and shutdown instructions; verify commands match Compose.
- [ ] 6.2 Run only the approved profiles within the measured WSL budget. Verify healthy services, disabled scheduler, loopback-only UIs and API, unpublished database and Prometheus ports, persistence after restart and shutdown with volumes retained.
- [ ] 6.3 Validate the OpenSpec change and record installed versions, image digests, service status, unresolved provider/vault choices, and the final Git state in a local handoff report.
