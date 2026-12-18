# Deployment review and Copilot work queue

**18 December 2026 | Review through `a38f16b` on `wip/d2-d3-tools`**

**Verdict: keep WSL2 and Docker.** The offline ledger and dated retrieval
follow the plan. The principal deviation is sequencing: dashboards and
tracking arrived before a replay engine. Keep them as an optional manual
preview, not proof of D2, unattended D3 or live-data readiness. Do not
replace PostgreSQL, switch schedulers or start a second implementation.

**Copilot: do [P0](../DEPLOYMENT.md#p0-verify-before-editing), then
[P1](#p1--make-the-review-screen-start) only.** The remaining items are
separate assignments. Use the [existing tasks](../openspec/changes/full-local-tool-stack/tasks.md).
Do not open a second OpenSpec change for the same tools or mark tasks done
because a file exists. No need to install a specific AI model or CLI.

## What changed and how it compares with the plan

| Stage and evidence | Progress | Remaining difference or correction |
| --- | --- | --- |
| D0, `e1532e7` | Offline guide, fictional journal, CLI and isolated SQLite exercise. | Keep the offline guide independent. Its synthetic charts are not measured performance. |
| D1, `3b7ad3e`, `cda198f`, `d597e08`, archived `ad55904` | OpenSpec, [base Compose](../compose.yaml), pinned [worker build](../Dockerfile), seven [migrations](../src/agentic_trading_lab/migrations/), [ledger](../src/agentic_trading_lab/storage.py) and [integration tests](../tests/test_d1_postgres.py). Transactional event keys, concurrency, rollback, snapshot hash, roles and cutoff rules align with the plan. | The archive missed an imported module on `main`. That caused `run-example` to fail before argument parsing. Corrected separately on `main` at `6b4f643`; this preview already had it. Do not reimplement D1. |
| D1 retrieval | [Dated evidence](../src/agentic_trading_lab/retrieval.py) first checks eligibility, revision, issuer, horizon, settlement and time. Full text and synthetic three-value vectors combine via reciprocal rank fusion. | Synthetic vectors prove plumbing, not natural-language quality. `search-vault` returns current text without historical cutoffs. Never mix it into replay. Text and vector version handling needs a mixed-version policy before real embeddings. |
| Preview, `e074753`, merges `f825bb3` and `0e86e99` | [Vault indexing](../src/agentic_trading_lab/vault_index.py), [review UI](../src/agentic_trading_lab/review_app.py), [API tests](../tests/test_api.py), [vault tests](../tests/test_vault_index.py) and tool profiles. Base and preview share the same worker code. | The overlay is **not on main**. Indexing code exists; no checkout vault is mounted by default. The example in the image is not a live Obsidian integration. |
| D3 preview, `a38f16b` | [Manual Node-RED flow](../node-red/flows.json), [settings](../node-red/settings.js), [monitoring](../monitoring/prometheus.yml), [profile definitions](../compose.tools.yaml) and [API guide](local-service-api.md). | Four of 17 active OpenSpec tasks were marked complete at review. These are task records, not a percentage of the trading system. The remaining UI, restart, manual retry, experiment and combined acceptance checks need evidence. |
| D2 research | A macro CSV quality checker and pinned numerical libraries exist. The `replay` profile provides MLflow and API infrastructure. | No historical session iterator, eligible equity universe, price adapter, walk-forward forecasts or cost-adjusted comparison yet. The optional macro snapshot is neither equity history nor a release-time database. |
| D3 automation / D4 forward paper | Node-RED remains the only planned scheduler. No recurring inject is configured. The [API](../src/agentic_trading_lab/api.py) settles a supplied fictional round trip synchronously. | Supplying both fills is accounting, not a prospective decision. No pause/resume execution state machine, feed freshness monitor, broker connection, model promotion or live paper book. Keep all disabled. |

## What was actually verified

- **Reproduced:** the original clean `main` import failure. After restoring
  the matching module and its tests, the host example reconciled correctly.
- **Executed in isolated test databases:** Python 3.12, the hash-pinned
  subset needed by the tests, PostgreSQL 17.10 and pgvector 0.8.5 from a
  locally cached image, with no published ports. Main: 19 passed, one
  optional macro test skipped in a data-free checkout. Preview: 21 passed
  with that local snapshot. Both applied migrations 0001–0007, then zero
  on retry, loaded ten fictional fixtures, restored a dump into a separate
  database and reproduced exactly two events and INR 99,996 on retry.
- **Checked statically:** base Compose resolves to `db` by default. The
  overlay plus all profiles parses. All six published ports declare
  `127.0.0.1`; PostgreSQL and Prometheus have no host mapping.
- **Reproduced before P1:** sending the resolved Streamlit command to
  the image's `agentic-lab` entrypoint exits 2 (`invalid choice: 'python'`).
  This is a command mismatch, not evidence that Docker or WSL needs reinstalling.
- **Not verified here:** building the full pinned images, the exact
  `pgvector/pgvector:1.0.0-pg17-bookworm` deployment, host restart,
  Windows forwarding, native Obsidian, Node-RED, MLflow, Streamlit, Grafana
  and gateway behaviour. The local test used a different pgvector build,
  not evidence to change the pin. Repeat checks on PC B; leave tests
  **BLOCKED** if prerequisites are unavailable. Do not downgrade silently.

## P1 — Make the review screen start

**One job: OpenSpec 4.2.** Files: [compose.tools.yaml](../compose.tools.yaml),
[review_app.py](../src/agentic_trading_lab/review_app.py) and focused checks
for this path. No migrations, new stack, scheduler, provider or replay work.

1. Pass P0. From the verified preview base, create a fresh branch with
   `git switch -c fix/d3-review-startup`. If it already exists, stop and
   confirm whether to resume. Do not reset anyone's edits.
2. **Fix the launch contract.** The image entrypoint is `agentic-lab`.
   The current Streamlit command appends `python -m streamlit ...` to that
   CLI; `python` is not a CLI subcommand. Override the entrypoint **only**
   for `streamlit` (for example `entrypoint: ["python", "-m", "streamlit"]`
   and a command starting with `run`). Keep the worker and API entrypoints.
   A file run by Streamlit is a script: replace the package-relative
   `.db_config` import with `agentic_trading_lab.db_config`. Do not add
   `sys.path` hacks. Preserve the dedicated dashboard role and private views.
3. **Show the right provenance.** Display balances, costs, run ID and
   snapshot hash from `dashboard_run_review`. The second table lists
   current note metadata, not evidence linked to a particular run. Label
   it accordingly. The [views](../src/agentic_trading_lab/migrations/0007_dashboard_mlflow_roles.sql)
   do not establish such a link. Never invent one or grant ledger writes.
4. **Check before starting anything.** Run the following in WSL Bash from
   the repository root. Check the merged service command/entrypoint and
   exercise the actual page, not only its HTTP health URL. Add a focused
   smoke test for the script launch or app render; use the existing tests
   for role isolation.

```bash
export D1_UID="$(id -u)" D1_GID="$(id -g)"
docker compose -f compose.yaml -f compose.tools.yaml --profile review config --quiet
docker compose -f compose.yaml -f compose.tools.yaml --profile review config --services
docker compose ls -a
docker image ls agentic-trading-lab-worker
```

5. **Isolated smoke test only.** Use an owner-approved fresh Linux checkout
   for this repair, not the active deployment. Check available resources,
   port 8501, image ownership and volume names first. The global `:d1` tag
   is shared across projects. If another deployment uses it, do not rebuild
   it: use an owner-approved isolated engine or a test-only Compose override
   assigning a unique new image tag to both `worker` and `streamlit`, or
   report **BLOCKED**. Never use working secrets, an existing database or
   any private notes. Do not run `up` without a service name. No host
   package installations or privilege changes. Stop at the first failure.

```bash
CHECK="review-check-$(date -u +%Y%m%d%H%M%S)"
echo "$CHECK"
docker volume ls --filter "label=com.docker.compose.project=$CHECK"
```

Only if the new project and volume are absent, the tag is safe to build,
and Docker and downloads are approved, use this same shell. The Bash array
below keeps the project and files fixed. If using an approved override,
include its `-f` argument in the array **before** any build or startup.

```bash
review=(docker compose -p "$CHECK" -f compose.yaml -f compose.tools.yaml --profile tools --profile review)
python3 scripts/init-d1-secrets.py
"${review[@]}" config --quiet
"${review[@]}" build worker
"${review[@]}" up -d --wait db
"${review[@]}" run --rm worker migrate
"${review[@]}" run --rm worker load-fixtures
"${review[@]}" run --rm --entrypoint python worker -B -m unittest discover -s tests -v
"${review[@]}" run --rm worker paper-run --run-id review-smoke-01 --snapshot-hash fictional-review-01
"${review[@]}" up -d --wait --no-build streamlit
"${review[@]}" ps
```

6. **Acceptance:** only database and review UI stay up. Confirm on the
   Windows browser at `http://127.0.0.1:8501` that the page actually
   renders `review-smoke-01`, `fictional-review-01`, INR 94,988 after
   entry, INR 99,996 after exit, fees 24 and net -4. No traceback.
   Empty note metadata is valid before indexing. Refresh twice. Repeat
   the exact `paper-run` command above: expect `idempotent_replay: true`,
   the same event keys and count 2. Confirm no extra rows or balances
   changed on refresh. A green health check alone is not a pass.
7. **Stop and return.** In the same shell stop only the services started
   here with `"${review[@]}" stop streamlit db`. Preserve volumes. If
   the browser or database tests cannot run, state exactly what remains
   unverified. Only tick 4.2 when the entire scenario is evidenced; if
   run-specific evidence links are required but unavailable leave it open.
   Record the starting SHA, diff summary, versions, results and blockers in
   a copy of [the form](../handoff/REPORT.template.txt) at
   `handoff/REPORT-<short-sha>-<attempt>.txt`. Keep changes on the local
   repair branch. The owner reviews them and returns the sanitised report.
   **Stop here. Do not continue into P2 without a new instruction.**

## Subsequent assignments, one at a time

| Order / OpenSpec | Concrete gap | Acceptance evidence on PC B |
| --- | --- | --- |
| P2 / 2.3, 3.1 | The CLI and API examples previously reused the same economic key with different run IDs. Use the separate API book in [the corrected example](local-service-api.md). Check the API's own loopback port, not `worker:8000`. | New request 201, identical retry 200, durable GET 200, two events, changed inputs 409, unauthenticated request 401. Same ID after restart. No credentials in output. |
| P3 / 3.2–3.3 | Manual Node-RED `Date.now()` creates a new run and book every click. Checking latest status is not retrying. The flow is currently mounted read/write from Git; the editor can change tracked files. Its settings read owner-only secret files. | Seed an editable working flow into dedicated data storage, not the tracked source. Verify the container user can read only the required secrets without making them public. Test a deliberate identical retry independently of “new example”. Restart with no automatic runs, unchanged Git checkout and a recoverable run ID. Do not assume safe mode from an environment variable alone. |
| P4 / 1.2–1.3 | No explicit host-note bind is supplied. `index-vault` on the packaged example does not index the Windows desktop. Current vault updates replace the current revision. | Use a separate opt-in, read-only mount of a small approved **fictional subfolder** only. Verify two imports, no source changes, correct source IDs, changed revisions and removed files. Document the empty-folder behaviour. Do not expose the whole vault or use this search as dated evidence. |
| P5 / 4.1 | The MLflow service is tracking infrastructure only. The one-shot worker has no configured tracking destination. | Verify an explicit internal tracking URI, a single fictional experiment, parameters, metrics, saved artifact, persistence after restart, and no ledger-write access. Do not use the gateway. |
| P6 / 4.3 | Grafana currently uses only the internal network; verify the published loopback UI is actually reachable on the target. `/metrics` shares the API listener, not a dedicated private-only port. | Verify Windows loopback access, authenticated Grafana, scrape target `api:8000`, `up=1`, and a request-rate change after a manual request. Reconcile the metrics exposure with the design. The panels are not forecasts, P&L or feed-freshness checks. |
| P7 / 5.1–5.2, 6.1–6.3 | OmniRoute is optional and the full stack can exceed the original WSL memory budget. | Keep the gateway off unless separately authorised. Record the independent paper run with it stopped. Record actual image IDs, profile resource peaks, restarts, retained volumes, unresolved tasks and OpenSpec validation. Leave untested items unchecked. |

The [design](../openspec/changes/full-local-tool-stack/design.md) recorded
7.5 GiB at planning time, not a permanent host specification. The seven
capped overlay services sum to **7,680 MiB** including the 2,048 MiB gateway
(5,632 MiB without it), before uncapped PostgreSQL, the one-shot worker,
builds and WSL overhead. Limits are **not** measured usage. Measure one
group at a time with `free -h` and `docker stats --no-stream`. Do not start
all profiles to satisfy a checklist. Keep the working D1 volume untouched.

## Return to the original trading goal

Before unattended operation, create a **separate D2 proposal**. First use
fictional exchange sessions with a holiday, missing bar, late release,
revision and corporate action. Freeze a reproducible input hash. At 09:00
IST on D predict whether the next eligible open exceeds today's open;
neither is known. Never let the D+1 open inform the D+1 09:00 decision.
Persist the forecast before the outcome and link evidence IDs, input hash
and model version. A dashboard list of notes is not that linkage.

Prove a chronological frequency baseline, then logistic regression, using
the [evaluation rules](market-data-and-paper-trading.md#3-replay-without-future-knowledge).
Keep forecast scoring separate from actual simulated cash, costs, skipped
and unfilled trades. Test each feature family against the same dates and
holdout. Require explicit rights and point-in-time coverage before real
NSE/BSE history. No live data, model accounts, scheduling, automatic
promotion or broker orders are authorised by this review.
