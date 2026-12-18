# Deployment review and Copilot work queue

**18 December 2026 | P1–P3 checkpoint `a17f230` plus the PC B gateway update**

**Next: [gateway check 5.1](../DEPLOYMENT.md#gateway-check-51) only.**
Find the first failing boundary **while the isolated gateway is running**.
Do not start the other profiles. This is not evidence of a RAM shortage.
Use the [PC B service map](../DEPLOYMENT.md#pc-b-what-should-be-visible)
to distinguish a missing screen from a service that is intentionally off.

**Verdict: keep WSL2 and Docker.** The offline ledger and dated retrieval
follow the plan. The principal deviation is sequencing: dashboards and
tracking arrived before a replay engine. Keep them as an optional manual
preview, not proof of D2, unattended D3 or live-data readiness. Do not
replace PostgreSQL, switch schedulers or start a second implementation.

P1–P3 implementation and verification are recorded in the WIP history.
**Eight of 17** OpenSpec tasks are checked; P1's 4.2 acceptance remains open
because run-specific evidence provenance is not linked in the curated views.
Do not repeat the completed P1/P2/P3 work or create another implementation.
Continue one task at a time using the
[active OpenSpec checklist](../openspec/changes/full-local-tool-stack/tasks.md).

## Gateway 5.1 network decision

| Evidence | What we can conclude | What we cannot conclude |
| --- | --- | --- |
| Earlier [attempt 2](../handoff/REPORT-7314511-gateway-check-20261218-attempt2.txt) | The selected daemon had no cached tag at that time. No container was started in that attempt. | Not a registry failure, a reason to downgrade or evidence about the later run. |
| Later owner report from PC B | The gateway started, reported healthy inside Docker and was stopped. The browser probe did not originate in the WSL shell. | No contemporaneous WSL HTTP result or reliable Windows UI confirmation. No proof of provider silence or completed worker checks. |
| A later shell failed to access Docker | Check shell identity, Docker permissions, selected context and daemon first. A group change may not apply to a terminal already open. | A failed daemon request cannot determine whether an image exists. It does not establish a registry, gateway or memory failure. |
| About ten image tags were counted | Old build tags and base layers can exist without any active processes. Shared layers also make tag sizes non-additive. | Not the count of active services, RAM demand or a measured out-of-memory event. |
| Compose declares a local UI and a 2 GiB limit | The [profile](../compose.tools.yaml) requests `127.0.0.1:20128` and the [test overlay](../compose.gateway-check.yaml) uses an internal-only bridge, disposable storage and no provider file. | A requested binding is not a live listener. A container limit is not measured usage. |

**Leading hypothesis, not a finding on PC B:** Docker's port publication
may be absent on the internal-only bridge. In the previously reported
Linux Engine 29.10.2 code, the [bridge skips gateway assignment on an
internal network](https://github.com/moby/moby/blob/docker-v29.10.2/daemon/libnetwork/drivers/bridge/bridge_linux.go#L1469-L1476).
The bridge enables [ordinary IPv4 host bindings on the selected network
gateway](https://github.com/moby/moby/blob/docker-v29.10.2/daemon/libnetwork/drivers/bridge/bridge_linux.go#L1589-L1600)
and [uses that selection when creating port mappings](https://github.com/moby/moby/blob/docker-v29.10.2/daemon/libnetwork/drivers/bridge/port_mapping_linux.go#L205-L220).
Here “gateway” means a Docker network route, not the OmniRoute application.
In the same release, both the [iptables](https://github.com/moby/moby/blob/docker-v29.10.2/daemon/libnetwork/drivers/bridge/internal/iptabler/port.go#L45-L48)
and [nftables](https://github.com/moby/moby/blob/docker-v29.10.2/daemon/libnetwork/drivers/bridge/internal/nftabler/port.go#L24-L27)
implementations skip per-port rules for internal networks. That explains
why a valid Compose request can coexist with an unreachable host port.
It does **not** establish the active backend, mapping or listener on PC B.
The similar [moby/moby#53960](https://github.com/moby/moby/issues/53960)
report concerns a different host; do not apply its host-specific remedies.

**Decision for this attempt: preserve isolation.** Keep the current
development-only service off the worker network. A Docker health check
probes the container's own loopback; the WSL shell, native Windows browser
and remote editor can each have a different `localhost`. Test each in order
using the [same-instance procedure](../DEPLOYMENT.md#gateway-check-51).

### Gateway repair proposal

**Decision for PC A after the report, not instructions to modify PC B.**
Use the first failing check, not a guessed fix. Stop the gateway first.

| Evidence from the same run | Smallest corrective action to review |
| --- | --- |
| Container loopback succeeds but its own interface refuses connections | Check the application listener. The [pinned image](https://github.com/cheaper-inference/OmniRoute/blob/v3.8.55/Dockerfile#L308-L310) already declares `HOSTNAME=0.0.0.0` and `PORT=20128`. Verify effective listening behaviour before proposing an in-container bind correction. Keep the **host** binding loopback-only. HTTP 4xx is a response, not a refused connection. |
| Both container addresses pass, internal bridge confirmed, no active publication and WSL cannot connect | Review the isolated UI path below. Changing Windows settings cannot create a missing Docker mapping. |
| Docker shows the expected mapping but WSL fails | Match the daemon, current container and timestamps. For native Docker, check host forwarding; for Desktop, identify the Windows publisher and the WSL integration path. Do not add another publisher to an occupied port. |
| WSL succeeds but Windows HTTP fails | Preserve Compose. For a [native WSL engine](https://learn.microsoft.com/en-us/windows/wsl/networking), check operator policy and effective mode. [localhostForwarding](https://learn.microsoft.com/en-us/windows/wsl/wsl-config) defaults on in NAT and is ignored in mirrored mode. For [Docker Desktop](https://docs.docker.com/desktop/features/networking/), review the Windows backend's forwarding and local policy instead. Escalate to the operator; do not reset either host. |
| HTTP succeeds on both hosts but UI fails | Check the actual `http://127.0.0.1:20128/` page in a native browser. Distinguish a local redirect, blocked page assets and a browser error. Do not follow external redirects, sign in or share account screens. |

**Only for confirmed missing publication:** keep OmniRoute on its single
internal network. In a separately approved test-only revision, remove the
ineffective port request from the app and give exactly one short-lived,
fixed-destination UI relay ownership of `127.0.0.1:20128`. Do not run the
normal profile, grant the app internet access or attach it to the worker.

```text
Windows browser -> loopback listener :20128 -> only this test OmniRoute :20128
                                               no providers / no paper network
```

- **Native Engine in WSL:** first establish that the Docker host can reach
  the exact test endpoint. A normal [internal bridge](https://docs.docker.com/engine/network/port-publishing/#gateway-modes)
  can allow host access even without port publication; `isolated` gateway
  mode differs. If reachable, prefer an unprivileged WSL listener pinned
  to that instance, not a permanent Windows port-forward or a hard-coded IP.
- **Docker Desktop:** the Linux bridge is [inside its VM](https://docs.docker.com/desktop/features/networking/networking-how-tos/#per-container-ip-addressing-is-not-possible).
  Do not assume Windows or the WSL client can route to the container IP.
  Review a dedicated relay with a loopback-published ingress and only the
  isolated app as its upstream. Require independently enforced outbound
  denial; a second ordinary bridge or disabled masquerading is not proof.
- **Acceptance before adoption:** no arbitrary destinations, Docker socket,
  provider files, persisted accounts or worker access. If these constraints
  cannot be enforced, stay blocked. Update the test's expected port owner
  and network membership explicitly; the current single-container check
  must not silently accept a relay. Repeat the timed WSL and Windows checks,
  observe no provider attempts, then verify both processes and the listener
  are gone before worker checks. Roll back by stopping only that test and
  returning to the original overlay, never by removing volumes.

### Later visibility gap

For the separate integrated checks (6.1–6.3), propose a **read-only**
overview in the existing review UI rather than another service. Show
configured location, last observed state, observation time and source
for each approved group. Distinguish intentionally stopped, untested,
unreachable and verified on Windows. An internal health probe cannot
assert that a browser rendered a page. Use approved status data, not a
Docker socket, admin credentials or start/stop buttons. This is not built,
not a 5.1 dependency and not permission to start monitoring.

### Measure resources by stage

Record `free -h` (available memory and swap) and `df -h .` before the
attempt. During the **gateway only** check, sample the specific container
with `docker stats --no-stream`, its restart count and `OOMKilled` flag.
Sample again during the UI check and after shutdown record host memory.
Label these observations as samples, not peak usage. A killed process or
exit 137 alone is not proof of a host-wide memory problem. Escalate only
with measurements such as a recorded OOM, repeated restarts under memory
pressure or an explicit allocation error.

If pressure is actually observed, stop only the new test service, retain
the existing deployment, and report the measurements. Later, on separate
approval, measure the worker by itself, then one operational group at a
time. If a stage cannot fit, defer the optional group and mark it **NOT
RUN**. Never start the full stack for a capacity estimate, reduce safety
checks or adjust WSL limits during 5.1. See the [service limit budget](#remaining-assignments-one-at-a-time).

## What changed and how it compares with the plan

| Stage and evidence | Progress | Remaining difference or correction |
| --- | --- | --- |
| D0, `e1532e7` | Offline guide, fictional journal, CLI and isolated SQLite exercise. | Keep the offline guide independent. Its synthetic charts are not measured performance. |
| D1, `3b7ad3e`, `cda198f`, `d597e08`, archived `ad55904` | OpenSpec, [base Compose](../compose.yaml), pinned [worker build](../Dockerfile), seven [migrations](../src/agentic_trading_lab/migrations/), [ledger](../src/agentic_trading_lab/storage.py) and [integration tests](../tests/test_d1_postgres.py). Transactional event keys, concurrency, rollback, snapshot hash, roles and cutoff rules align with the plan. | The archive missed an imported module on `main`. That caused `run-example` to fail before argument parsing. Corrected separately on `main` at `6b4f643`; this preview already had it. Do not reimplement D1. |
| D1 retrieval | [Dated evidence](../src/agentic_trading_lab/retrieval.py) first checks eligibility, revision, issuer, horizon, settlement and time. Full text and synthetic three-value vectors combine via reciprocal rank fusion. | Synthetic vectors prove plumbing, not natural-language quality. `search-vault` returns current text without historical cutoffs. Never mix it into replay. Text and vector version handling needs a mixed-version policy before real embeddings. |
| Preview, `e074753`, merges `f825bb3` and `0e86e99` | [Vault indexing](../src/agentic_trading_lab/vault_index.py), [review UI](../src/agentic_trading_lab/review_app.py), [API tests](../tests/test_api.py), [vault tests](../tests/test_vault_index.py) and tool profiles. Base and preview share the same worker code. | The overlay is **not on main**. Indexing code exists; no checkout vault is mounted by default. The example in the image is not a live Obsidian integration. |
| D3 preview, `a17f230` | Streamlit launch repair, authenticated API contract and [manual Node-RED flow](../node-red/flows.json) with isolated data-volume seed and persistent retry context. | API and Node-RED run/retry/restart checks passed. Streamlit startup/render smoke check passed; 4.2 remains unchecked until run-specific evidence provenance exists. MLflow, monitoring, OmniRoute and integrated-stack acceptance remain open. |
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
- **P1–P3 checkpoint:** the worker suite passed 22 tests with one optional
  macro test skipped. P1's page/render check and P2's API acceptance passed.
  Node-RED was tested in an isolated Compose project: manual run, same-input
  retry (`200`, idempotent), status, safe restart, pause/resume and persisted
  context. The test services were stopped and their volumes retained.
- **Still unverified:** native Obsidian, MLflow experiment tracking,
  Prometheus/Grafana runtime, gateway publication and Windows UI access,
  zero provider requests, worker independence in this attempt and full
  integrated-stack acceptance. Leave those
  tasks open until their target checks pass; do not infer them from Compose
  configuration alone.

## P1 — Review screen (implementation verified; acceptance remains open)

The launch repair and focused smoke test are in `a17f230`. The rendered
fictional run/retry check passed. The original task below is retained as its
acceptance record, not as a request to create another branch or repeat the
implementation. Keep OpenSpec 4.2 unchecked until evidence can be linked to
individual runs without inventing provenance or granting ledger writes.

**One job: OpenSpec 4.2.** Files: [compose.tools.yaml](../compose.tools.yaml),
[review_app.py](../src/agentic_trading_lab/review_app.py) and focused checks
for this path. No migrations, new stack, scheduler, provider or replay work.

1. **Historical setup:** P0 was completed on the verified preview base.
   The repair is now part of the canonical WIP line; do not create another
   `fix/d3-review-startup` branch or reset anyone's edits.
2. **Launch-contract finding:** the old image entrypoint was `agentic-lab`.
   The old Streamlit command appended `python -m streamlit ...` to that
   CLI; `python` is not a CLI subcommand. The repair overrides the entrypoint **only**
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
7. **Completion record:** P1 launch repair and focused smoke test passed on
   `a17f230`. Keep 4.2 open until run-specific evidence can be linked without
   inventing provenance. P2 and P3 have since been completed in the WIP line;
   see the table below. Do not rerun this historical recipe or create a
   separate repair branch.

## Remaining assignments, one at a time

| Order / OpenSpec | Concrete gap | Acceptance evidence on PC B |
| --- | --- | --- |
| First / 5.1, then 5.2 separately | The container reportedly became healthy; the host UI path is unresolved. | Use the [test-only overlay](../compose.gateway-check.yaml). Verify actual binding, WSL HTTP, Windows HTTP, visible UI and no provider requests in one run. Stop the test gateway. Only then prove worker independence. Review credential handling separately in 5.2. |
| P2 / 2.3, 3.1 — complete | The corrected API example uses a separate fictional book and checks conflict and authentication responses. | Verified loopback API: create 201, identical retry 200, status 200, changed inputs 409, missing authentication 401; durable state after API restart. |
| P3 / 3.2–3.3 — complete | Node-RED seeds an editable flow into its volume, runs only manually in safe mode and persists retry context. | Verified manual run/status/retry, two ledger events, safe restart without an automatic run, unchanged tracked flow and pause/resume. |
| P4 / 1.2–1.3 | No explicit host-note bind is supplied. `index-vault` on the packaged example does not index the Windows desktop. Current vault updates replace the current revision. | Use a separate opt-in, read-only mount of a small approved **fictional subfolder** only. Verify two imports, no source changes, correct source IDs, changed revisions and removed files. Document the empty-folder behaviour. Do not expose the whole vault or use this search as dated evidence. |
| P5 / 4.1 | The MLflow service is tracking infrastructure only. The one-shot worker has no configured tracking destination. | Verify an explicit internal tracking URI, a single fictional experiment, parameters, metrics, saved artifact, persistence after restart, and no ledger-write access. Do not use the gateway. |
| P6 / 4.3 | Grafana currently uses only the internal network; verify the published loopback UI is actually reachable on the target. `/metrics` shares the API listener, not a dedicated private-only port. | Verify Windows loopback access, authenticated Grafana, scrape target `api:8000`, `up=1`, and a request-rate change after a manual request. Reconcile the metrics exposure with the design. The panels are not forecasts, P&L or feed-freshness checks. |
| P7 / 6.1–6.3 | The full stack can exceed the original WSL memory budget. | Keep the gateway off for the paper workflow. Record actual image IDs, profile resource peaks, restarts, retained volumes, unresolved tasks and OpenSpec validation. Leave untested items unchecked. |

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
