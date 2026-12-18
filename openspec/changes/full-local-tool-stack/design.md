# Design

## Context

See proposal.md for motivation and the two capability deltas for behavior. The current branch already has a manually invoked Python worker and PostgreSQL/pgvector Compose service. Its network is internal and its database is durable. The project WSL vault currently contains only vault/Example.md. The WSL guest reports 7.5 GiB RAM, 8 CPUs, and ample free disk, so several services can be prepared but should not all be mandatory in every run.

## Goals / Non-Goals

**Goals:**
- Preserve the D1 command and database volume while adding separately invokable service profiles.
- Use one Python runtime for the worker, API, analysis libraries, LangGraph, and review app.
- Make Node-RED the only scheduler, disabled at startup; make OmniRoute development-only.
- Keep database roles scoped to ledger writes, retrieval, dashboard reads, and MLflow tracking.
- Allow the project vault to be mounted read-only, with the root path supplied explicitly.
- Bind user-facing interfaces only to Windows loopback forwarding from WSL.

**Non-Goals:**
- Starting recurring paper runs, selecting a model provider, sending notes to a hosted model, connecting a real market feed, or enabling broker orders.
- Installing n8n beside Node-RED, LiteLLM beside OmniRoute, SigNoz beside Prometheus/Grafana, or CrewAI beside LangGraph.
- Treating Obsidian as a server or adding a vault-writing plugin.

## Decisions

1. **Keep D1 Compose intact; add an overlay.** Preserve compose.yaml for the D1 acceptance path and add compose.tools.yaml for the added services. Use named profiles for workflow, replay, review, monitoring, and development-gateway services. The default D1 command continues to start only PostgreSQL and one-shot commands.

2. **Keep one Python worker image.** Add pinned FastAPI/Uvicorn, Streamlit, MLflow client, DuckDB, pandas, NumPy, scikit-learn, NetworkX, LangGraph, and Prometheus client dependencies to the existing worker environment. Do not add one container per Python library. Use LangGraph for resumable workflow logic when that workflow is implemented; fixed simulation and risk checks remain ordinary Python.

3. **Use the documented primary services.** Pin Node-RED 5.0.11-24, MLflow 3.18.2, Streamlit 1.68.0, Prometheus 3.17.0, Grafana OSS 13.4.0, and OmniRoute 3.8.55. Node-RED is selected over n8n; OmniRoute over LiteLLM; Prometheus/Grafana over SigNoz. Pin image digests after pulling and record them with the deployment notes. Official references: [Node-RED image tags](https://github.com/node-red/node-red-docker), [MLflow releases](https://pypi.org/project/mlflow/), [Streamlit releases](https://pypi.org/project/streamlit/), [Prometheus releases](https://prometheus.io/download/), [Grafana OSS](https://grafana.com/grafana/download?edition=oss&platform=docker), and [OmniRoute releases](https://github.com/cheaper-inference/OmniRoute/releases).

4. **Separate traffic and data by purpose.** Keep the existing internal database network for paper services. Use private service names for container calls. Keep OmniRoute on a development-only network. Do not attach the worker to provider egress. The preview allows loopback UIs and the authenticated run API, not published database or Prometheus ports. The current `/metrics` path shares the loopback API listener; confirm that boundary explicitly before accepting monitoring. See [P6](../../../docs/deployment-review.md#remaining-assignments-one-at-a-time).

5. **Keep the workflow inert on startup.** Ship a manual Node-RED flow, but configure it in safe mode or with its timer disabled. A flow must call the tested FastAPI run and status endpoints; it must not build a second paper ledger. Expose manual run/status APIs on loopback and require local authentication for administrative UIs.

6. **Isolate experiment and dashboard access.** Create a separate MLflow database role/database or equivalent backend boundary and a persistent artifact volume. Create a dedicated dashboard reader for curated SQL views. Prometheus reads metrics only. None of these roles can write ledger events.

7. **Mount only the project vault.** Configure a single explicit read-only bind mount for the project vault directory. The database index is derived and replaceable; Markdown remains authoritative. Use PostgreSQL full-text search when no model provider is configured. Leave actual private-vault paths out of Compose and Git.

8. **Use local secrets and profile resource limits.** Keep provider credentials in OmniRoute's persistent local SQLite store encrypted with `STORAGE_ENCRYPTION_KEY` from an ignored local secret file. Generate unique dashboard, JWT, and API-key signing secrets locally; never commit or log their values. Keep provider keys absent until the owner configures them locally. Set conservative memory caps and start services by profile so the complete stack does not exceed WSL memory.

## Risks / Trade-offs

- [Several always-on services compete for 7.5 GiB WSL RAM] -> Keep optional profiles, enforce memory limits, and start only the needed profiles; no model-serving runtime is included.
- [A forgotten Node-RED timer could create unattended runs] -> Start in safe mode, ship no active schedule, and require an explicit manual enable action.
- [A local gateway could leak note content to an external API] -> Keep OmniRoute disconnected from the worker by default and require an explicit provider plus model route before any request can be sent.
- [Obsidian on Windows may not directly browse the WSL path in this managed environment] -> Keep the project Markdown usable without Obsidian and defer any alternate vault path until the owner supplies it.
- [Optional services may drift from their pinned images] -> Pin image tags and digests, record versions, and update them through a reviewed change.

## Migration Plan

1. Preserve the existing D1 checkout, Compose project, and named database volume.
2. Add optional service definitions and local secret initialization; do not start a scheduler.
3. Build the shared worker image, start PostgreSQL, apply additive migrations, and verify the D1 paper path still works.
4. Start API and service profiles in dependency order; verify health endpoints and local-only port bindings.
5. Open the project vault in Obsidian if the Windows app is installed and configure only the explicit project vault path for read-only indexing.
6. For rollback, stop only the optional tool profiles and keep volumes. Do not remove the D1 database volume.

## Open Questions

- Which hosted provider, if any, the owner wants to configure for OmniRoute; gateway setup proceeds without one.
- Whether the owner later wants to add a separate personal Obsidian vault path; the initial setup uses only the project vault.
