# Current implementation and deployment status

**Handoff snapshot: 18 December 2026**
**Purpose:** Give a new assistant an evidence-based starting point without
replacing or deleting the project's original plan, deployment instructions,
review notes, or OpenSpec acceptance checklist.

This is a status snapshot, not permission to deploy services or change the
design. If repository state has advanced beyond the commit below, inspect the
current Git state and update this snapshot only after verifying the newer
evidence.

## Executive summary

- **Later PC B update, 18 December: 5.1 remains BLOCKED.** The owner
  reports OmniRoute reached Docker health and was stopped. The [older
  missing-image report](../handoff/REPORT-7314511-gateway-check-20261218-attempt2.txt)
  predates that run. No same-run WSL and Windows UI evidence was supplied.
  A later Docker access error in a different shell is a separate issue.
  No full-stack resource failure has been measured. Follow the
  [5.1 checks](../DEPLOYMENT.md#gateway-check-51) before any worker tests.
- The D2/D3 implementation baseline is **pushed to GitHub** on
  `wip/d2-d3-tools`, at `b49987461cdb2b6fdd15d81a5644f1c595ae60ce`. The local
  WIP worktree was clean at that commit, and a direct GitHub ref check
  confirmed the same SHA. This status document is a separate documentation-only
  addition on top of that implementation baseline.
- This means the **source code is in the cloud repository**. It does **not**
  mean the services have been deployed to a hosted cloud machine. The Compose
  stack is designed for local WSL/Docker use; no hosted runtime deployment is
  part of this work.
- GitHub `main` remains at `6b4f64313a65e296557e44aa9970668dfabbaade`.
  WIP includes that main commit, but WIP has not been merged into main and no
  pull request was opened.
- The previous checkpoint reported **8 of 17** OpenSpec tasks complete.
  Nine tasks remain unchecked. Some services are configured and some paths
  have been tested, but the complete D2/D3 stack has not passed integrated
  acceptance.
- Do not describe the project as a working forecasting system or as ready for
  unattended/live trading. The implemented worker settles a supplied
  fictional round trip; it does not predict prices or place orders.

## Original intent

The D1 baseline is a local, offline-capable paper ledger using PostgreSQL and
pgvector, with a Python worker and dated evidence retrieval. The active
OpenSpec change, `openspec/changes/full-local-tool-stack/`, extends that
baseline in stages:

- **D2 — research and evaluation:** Parquet/DuckDB snapshots, a chronological
  scikit-learn baseline, MLflow experiment tracking, and retrieval evaluation.
- **D3 — local operations and review:** FastAPI worker API, Node-RED as the
  only scheduler (inert by default), read-only Streamlit review, and
  Prometheus/Grafana monitoring.
- **Optional development gateway:** OmniRoute, isolated from the paper worker
  and without provider credentials by default.
- **Notes source:** explicitly scoped, read-only project Obsidian/Markdown
  ingestion. Do not mount or index a user's whole home directory or private
  vault without an explicit decision.

The source proposal and design remain in
[proposal.md](../openspec/changes/full-local-tool-stack/proposal.md) and
[design.md](../openspec/changes/full-local-tool-stack/design.md). The original
operational instructions remain in [DEPLOYMENT.md](../DEPLOYMENT.md), the
existing review and sequencing guidance in
[deployment-review.md](deployment-review.md), and the acceptance record in
[tasks.md](../openspec/changes/full-local-tool-stack/tasks.md). **Keep those
files intact; this document supplements them and does not override them.**

## Implemented and checked

The checklist currently marks these eight tasks complete:

| OpenSpec task | Implemented | Recorded evidence / boundary |
| --- | --- | --- |
| 1.1 | Hash-pinned analysis, workflow, API and review dependencies in the shared worker image. | Image/import checks were recorded in the WIP work. |
| 1.2 | Explicit read-only project-vault ingestion and indexing. | Idempotence, unchanged source hash and path scoping were checked. This does not mean the native Obsidian app was installed or opened. |
| 2.1 | Additive DB migrations, separate service roles, and curated dashboard views. | Role and privilege checks are part of the recorded worker validation. |
| 2.2 | Authenticated PostgreSQL-backed FastAPI run/status endpoints. | Manual fictional run, durable status and identical-retry behaviour were checked. |
| 2.3 | API contract and local authentication instructions. | The documented loopback request/status flow was checked. |
| 3.1 | Compose overlay with optional profiles, bounded services, private networks, loopback UI/API bindings, local secrets and persistent volumes. | Compose configuration was checked; database and Prometheus have no host-published ports. |
| 3.2 | Node-RED safe-mode manual flow, seeded into its volume, with persisted retry context. | Manual run/status/retry, restart without automatic run, and pause/resume were checked in an isolated project. |
| 3.3 | Workflow operation instructions. | Startup, manual execution, pause, restart and stop guidance was checked against the overlay. |

The worker suite on the consolidated WIP checkpoint reported **22 passed and
one optional macro test skipped**. The optional skip is not a failure, but it
does not validate the absent data-dependent macro path.

## Configured or partially checked, but not accepted as complete

| Area | Current state | What remains before calling it complete |
| --- | --- | --- |
| Native Obsidian | Project-vault indexing code exists; no native app acceptance is recorded. | Task 1.3: open the project vault in the native app and verify the example note without plugins/account dependencies. |
| MLflow | Service/profile, tracking DB role and persistent artifact volume are configured. | Task 4.1: record and view a fictional experiment, verify persistence and prove it lacks ledger-write access. Runtime tracking is not verified. |
| Streamlit review | Launch repair and page/render smoke check were recorded; read-only curated views exist. | Task 4.2 remains open: run-specific evidence provenance is not linked in the curated views. Do not invent provenance or grant write access to make the screen look complete. |
| Prometheus/Grafana | Services, scrape configuration and dashboard provisioning are present. | Task 4.3: verify runtime scrape health, dashboard access and loopback binding on the target. `/metrics` shares the API listener; resolve/record that exposure boundary. |
| OmniRoute | Configured; healthy inside Docker per owner. A loopback mapping is requested, not yet proven. | 5.1: confirm the [host/UI path](deployment-review.md#gateway-51-network-decision), provider silence and shutdown. Then confirm the worker runs independently. 5.2 is separate. |
| Integrated setup | A deployment guide and service profiles exist. | Tasks 6.1–6.3 remain unchecked for the full documented startup/backup/shutdown sequence, measured approved-profile operation, and final version/image/runtime/Git report. |

The current task list has these **nine unchecked items**: 1.3, 4.1, 4.2,
4.3, 5.1, 5.2, 6.1, 6.2 and 6.3. Read the acceptance text in `tasks.md`;
do not mark a task done from configuration alone.

## Safety and scope boundaries

- The stack is paper-only. No real exchange feed, broker, order endpoint,
  unattended schedule, model promotion, or live trading is implemented or
  authorised by this status.
- Node-RED starts safely and does not run an automatic schedule. Its flow is
  manual and calls the worker API; it is not a second ledger.
- OmniRoute is optional and is not connected to the worker by default.
  Provider keys are not configured. Do not add them to Git, chat, logs, or
  the worker image.
- Local service secrets are kept in ignored local files initialized by
  `scripts/init-d1-secrets.py`. Never print, copy into this document, or
  consolidate secret values/passwords. Keep service credentials distinct.
- Do not start every profile together. The design records a constrained WSL
  memory budget; measure resources and follow the staged instructions in
  `deployment-review.md`.
- Do not touch the retained D1 database/volume to test preview services.
  Use the isolated project and fresh test database procedures in the
  deployment instructions.

## Git and worktree context

The WIP commit `b499874` is a merge commit containing both the verified P1–P3
checkpoint `a17f230` and GitHub `main` at `6b4f643`. The original
`fix/d3-review-startup` label referred to `a17f230`. The commit remains
in the preview history after retiring the remote label.

The local Git remotes have nonstandard names: `github` points to GitHub, while
`origin` points to a local Windows checkout. Do not assume `origin/main` is
the current GitHub `main`. At the snapshot, local `main` was older than
GitHub `main`; WIP had the GitHub main commit merged. The separate fix
worktree was clean and checked out on the fix branch. Git branch names remain
after merges unless explicitly deleted; their continued presence does not
mean they contain uncommitted changes.

Maintain `main` and `wip/d2-d3-tools` on GitHub. No change to a deployment
PC's local branches or worktrees is required.

## Runtime deployment status and limits of observation

The earlier P1–P3 verification used isolated local Compose projects. Their
test services were stopped and their volumes retained. The last recorded
observation said the existing D1 database container was the only container
still running.

That earlier runtime state could **not** be rechecked while writing the original snapshot:
the current process was denied access to `/var/run/docker.sock`. Treat the
container status above as the prior recorded state, not a live check. No
complete tool stack was deployed to a hosted cloud runtime.

## Suggested continuation for the next assistant

1. Read this handoff, the project [README](../README.md),
   [deployment runbook](../DEPLOYMENT.md), [deployment review](deployment-review.md),
   and the active [OpenSpec checklist](../openspec/changes/full-local-tool-stack/tasks.md).
2. Verify the actual checkout, current branch, dirty state, and GitHub refs
   before acting. Continue on `wip/d2-d3-tools`; do not infer that a local
   branch is unpublished or that a GitHub code push means a service is
   running.
3. **Owner priority update:** start with [5.1](../DEPLOYMENT.md#gateway-check-51)
   before 5.2 and 1.3. Verify OmniRoute without providers and the worker
   with it stopped. This changes the order of checks, not their completion
   status. Do not repeat P1–P3 or assume hosted access.
4. Preserve all existing instructions and evidence. Do not delete branches,
   alter secrets, start all profiles, or connect external providers as part
   of routine continuation.
5. Update this status only when new implementation or runtime evidence is
   actually observed; keep OpenSpec task boxes aligned with their acceptance
   evidence.
