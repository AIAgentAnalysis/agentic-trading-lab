# Proposal

## Why

The verified D1 milestone provides a durable paper ledger and fictional note retrieval, but the project still needs its local development and operations tools prepared before the agent workflow can be connected. A coherent, private tool stack lets the owner add replay analysis, orchestration, experiment review, and an optional model gateway in measured steps.

## What Changes

- Add the documented primary services: FastAPI worker interface, Node-RED scheduler with scheduling disabled by default, MLflow tracking, read-only Streamlit review, and Prometheus plus Grafana monitoring.
- Add the already selected OmniRoute as a separate development-only gateway, with no provider credentials or connection to paper-ledger writes by default.
- Add the project's Python analysis and agent libraries to the single worker image, including DuckDB, pandas, NumPy, scikit-learn, NetworkX, and LangGraph.
- Prepare the project Obsidian folder as an explicitly configured, read-only Markdown source. Do not search or mount the user's home directory. The current project vault contains only the fictional Example note.
- Keep service data on persistent local volumes, bind user interfaces to loopback, and keep database roles and networks separated by purpose.
- Document the services, startup order, URLs, local-only credentials, stop/restart steps, and which external choices are still needed.

## Capabilities

### New Capabilities
- `local-tool-services`: Run the project's private analysis, workflow, tracking, review, monitoring, and development-gateway tools with explicit service boundaries.
- `obsidian-vault-ingestion`: Read an explicitly configured Obsidian Markdown folder without modifying source notes or indexing unrelated files.

### Modified Capabilities
- None. The offline guide remains a standalone, no-network experience.

## Impact

Affected areas include Docker Compose definitions and secrets, Python dependency locks and worker/API code, PostgreSQL roles and migrations, Node-RED flow configuration, read-only review views, MLflow storage, Prometheus/Grafana configuration, and deployment documentation. The setup remains paper-only; no live orders, market-data provider, or hosted model account is connected by this change.
