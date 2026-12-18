# Agentic Trading Lab

Practise Indian equity paper trading with fictional prices and virtual rupees.
This repository contains an offline guide, two read-only Copilot roles and
a **Milestone 1 Python simulator** with a CLI, optional FastAPI routes and
PostgreSQL and SQLite test backends. It does not fetch prices, run autonomous
agents, connect to a broker or place orders.

## Opening this project on another PC

**For you:** start with the [tool choices and installation locations](DEPLOYMENT.md#tool-choices-and-installation-locations)
or the [browser comparison table](docs/lab-explorer.html#tools). On the D1 branch, the tested deployment is [Docker Compose](DEPLOYMENT.md#d1-deploy-the-offline-worker-with-docker-compose)
on WSL2 or native Linux. Keep desktop tools native. D1 contains one Python
worker image and one private PostgreSQL/pgvector service; later-stage tools
are design choices, not installed services.
For the full picture, open the [tool connection diagram](docs/lab-explorer.html#connections).
Compare Node-RED with n8n, trace a coding request through optional OmniRoute,
and select any tool to see its role. The [Windows one-pager](docs/windows-pc.html)
is a smaller host view, not the complete architecture.

**For Codex on the target PC:** start with [DEPLOYMENT.md](DEPLOYMENT.md).
Send the full commit ID and choose **one** prompt:

- [Implement D1](DEPLOYMENT.md#implement-d1) to extend the existing worker
  on a new branch with Compose, PostgreSQL integration and recovery tests,
  pgvector and dated note search. Do not start a second implementation.
- [Verify D0 only](DEPLOYMENT.md#verify-d0-only) to check this offline
  guide and exercise without installing or building anything.

The original baseline commit contains no Compose stack. This D1 branch adds
a manually invoked offline worker and private PostgreSQL database. The
implementation prompt above checks out and edits a branch; use the [D1
runbook](DEPLOYMENT.md#d1-deploy-the-offline-worker-with-docker-compose) to
start the services.

**For the return trip:** Codex fills a copy of the [report template](handoff/REPORT.template.txt)
on PC B. Review the sanitised report and transfer it manually to PC A for
analysis. Git carries reviewed instructions and code, **not** completed
reports. See [the handoff steps](DEPLOYMENT.md#temporary-transfer-between-workspaces).

The [deployment view](docs/lab-explorer.html#workspace) separates the
temporary two-PC handoff from the planned trading system. For spec-driven
development (SDD), the [OpenSpec acceptance scenarios](openspec/specs/offline-starter/spec.md)
describe what a fresh checkout must do. The CLI is optional, not a runtime
dependency.

## Check the existing Python worker

From the repository root, use Python 3.12+ with SQLite support. No package
installation, credentials, PostgreSQL server or network is needed for these
exercise checks. Use a fresh terminal for the temporary import path.

```sh
# Linux / WSL2
python3 -B -m unittest discover -s tests -v
PYTHONPATH=src python3 -B -m agentic_trading_lab run-example
```

```powershell
# Native Windows with the Python launcher (select your installed 3.12+ version)
py -3.13 -B -m unittest discover -s tests -v
$env:PYTHONPATH = "src"
py -3.13 -B -m agentic_trading_lab run-example
```

The [tests](tests/test_milestone1.py) check the journal, retry and duplicate
event rules and invalid inputs. The optional macro check skips when local
data is absent. The CLI runs the same exercise twice in memory. Expect
`sqlite-test-only`, `SETTLED`, INR 94,988 after entry, INR 99,996 after exit,
net INR -4, `retry_idempotent_replay: true` and exactly two ledger events.
This does **not** verify PostgreSQL, restart recovery or API behaviour.

The operational FastAPI service now requires PostgreSQL and a local bearer
token; it never falls back to SQLite. SQLite remains limited to the original
exercise and isolated tests. See the [API contract and local authentication
guide](docs/local-service-api.md). Do not put credentials on command lines or
commit local configuration.

## Start the D1 offline worker

From Ubuntu WSL2, create local-only credentials, build the worker image, then
start PostgreSQL and apply migrations. The Compose stack has no host ports,
HTTP listener, scheduler, model route or market connection.

```bash
python3 scripts/init-d1-secrets.py
sudo docker compose -p agentic-d1 build --pull worker
sudo docker compose -p agentic-d1 up -d db
sudo docker compose -p agentic-d1 run --rm worker migrate
sudo docker compose -p agentic-d1 run --rm worker load-fixtures
sudo docker compose -p agentic-d1 run --rm worker paper-run --run-id paper-example-20261217-a
sudo docker compose -p agentic-d1 run --rm worker retrieve --query "cash reserve risk control" --issuer-id FIC-ISSUER-01 --trading-horizon next_session --session 2026-12-17 --cutoff-ist 09:00
```

For the isolated test, backup, restore and stop instructions, follow the
[D1 runbook](DEPLOYMENT.md#d1-deploy-the-offline-worker-with-docker-compose).
The original run-example command remains the in-memory SQLite exercise.

## Market data and paper trading

Read the [provider comparison and build guide](docs/market-data-and-paper-trading.md)
for Indian data fees, private-use restrictions, historical imports, model
training, forward testing and automated recovery. The [Sources view](docs/lab-explorer.html#sources)
summarises the choices. No account or purchase is needed to explore the design.

The original research PC has a one-time **2016–2025 Federal Reserve snapshot**
of INR per USD and US Treasury yields, not NSE/BSE stock prices. The
[source links, checksums and timing limitations](docs/market-data-and-paper-trading.md#what-was-collected)
describe how to verify it. Data and model directories are not included in Git.
The offline guide does not load these files.

## Explore the proposed system

Open the [interactive lab guide](docs/lab-explorer.html#start) in a browser
with JavaScript enabled. **Start here** shows the recommended tools and how
one forecasting workflow can use two clocks:

- **Replay history:** select 3, 4 or 10 years. Move the test quarter to see
  which observations are available for fitting and tuning, and which stay
  unseen. The line is fictional, not historical market performance.
- **Next session:** compare missing permissions, late data and a ready feed.
  The proposed forward test uses a new virtual ledger, not backtest profits.
  Fresh data requires explicit permission for the intended use.

The [system map](docs/lab-explorer.html#map) shows one proposed system:
Node-RED starts and monitors runs via FastAPI, agent roles investigate
evidence, and Python enforces risk and paper accounting. n8n is an
alternative, not an additional scheduler. Try **One system** to trace a
late price, slow reader or retry. Select **Daily loop** and **Play loop**
for a fictional day. The [tool guide](docs/lab-explorer.html#tools) starts
with our picks. Clear filters for alternatives.
It works offline, saves nothing and does not train a model or access a feed.
External reference links need internet.

OmniRoute is an optional development gateway, not a way to turn every chat
account into an API. No providers are connected. Native coding tools can
stay on their approved routes. The paper worker does not need a language
model. Start the research loop with Python functions. LangGraph can manage
branching and retries; LangChain can integrate an approved model with tools.
Neither is required for the numerical baseline or for viewing Markdown notes.

## Try it without installing anything

Open the repository folder in your editor on Windows, WSL2 or Linux.
The first step works without an assistant. Steps 2 and 3 are optional.

1. Open [the example](vault/Example.md) in VS Code. Calculate the result by hand.
2. With GitHub Copilot Chat access, select **paper-analyst** in the agent picker
   and send: `Analyse vault/Example.md. Show the cash balance before, during and after.`
3. In a new chat, select **paper-reviewer**, paste the first answer and send:
   `Check this against vault/Example.md and explain any differences.`
4. Record your takeaway in a new Markdown file inside `vault/`. Only the
   example is tracked there by default. Back up your own entries separately.

The two [agent profiles](.github/agents/) are instructions for Copilot, not
separate model installations. You pass the answer between them yourself.
Git ignores private entries, but that does not prevent a chat tool from reading
them. Use fictional data and never include credentials or account details.

## Choose how to view the journal

The vault is a folder, not a database or server. **Obsidian is the preferred
viewer from the first build**, not a prerequisite for the offline guide.
The planned [retrieval workflow](docs/market-data-and-paper-trading.md#retrieval-from-the-first-build)
indexes only approved notes, not everything the editor can open.

- **VS Code:** built-in Markdown preview is enough for the exercise.
- **Native Obsidian (preferred):** use an approved installation for your OS
  and open the repository's `vault` folder. For Ubuntu in WSL2, download the
  Linux **Debian amd64** package from [Obsidian](https://obsidian.md/download).
  Install the local `.deb` with Ubuntu's package manager in WSL, not on Windows.
  Launch `obsidian` as your normal Linux user. If the shell is pointing at an
  unavailable display, try `DISPLAY=:0 obsidian` for that launch only.
  Choose **Open folder as vault** and select the checkout's `vault` folder.
  [WSLg](https://learn.microsoft.com/windows/wsl/tutorials/gui-apps) displays
  the Linux window on Windows. Docker is not needed.
- **Docker in WSL2 (optional browser access):** the
  [LinuxServer Obsidian image](https://docs.linuxserver.io/images/docker-obsidian/)
  is third-party software, not an official Obsidian server. Persist `/config`
  outside the repository, bind only `./vault` as `/vault`, and match the
  container's PUID/PGID to the WSL user's IDs. Publish HTTPS only on
  `127.0.0.1:3001:3001` and open `https://localhost:3001`. Configure
  authentication before use; the image has none by default. Do not expose it
  publicly or mount the Docker socket. Open `/vault` inside the app.

## What would require more software?

| Goal | Requirements |
| --- | --- |
| Simulate trades in code | Python 3.12+ with SQLite for isolated tests; the D1 Compose worker and PostgreSQL for the durable paper ledger. |
| Analyse historical prices | Licensed history, Parquet and DuckDB for reproducible research snapshots. |
| Show a dashboard | Streamlit in the project's Python virtual environment. |
| Test numerical forecasts | pandas, NumPy and scikit-learn on earlier data only. Log comparisons in MLflow; test LightGBM as a challenger. |
| Automate and inspect runs | Node-RED calls a Python worker through FastAPI once the offline workflow works. |
| Interpret unstructured reports | Optional approved hosted API. Chat access alone does not authorize automation. |

None of these extras are required for the example. No broker API key, real
capital, or paid market feed is needed.

## Plan implementation work with OpenSpec

This workspace uses OpenSpec with project-local Codex skills. OpenSpec keeps
active proposals and completed change records in `openspec/`; its skills live
in `.agents/skills/`. The project config records the paper-trading, data-use,
ledger, and model-promotion guardrails.

In Codex, select `openspec-explore` to clarify an uncertain milestone or
`openspec-propose` to draft a specific change. Review the proposal, requirements,
design, and tasks under `openspec/changes/` before starting implementation with
`openspec-apply-change`. When the implementation is complete, use
`openspec-sync-specs` and `openspec-archive-change` to update the durable specs
and retain the change history. Restart Codex if the new skills do not appear.

Start with one bounded milestone at a time. OpenSpec is a planning and review
workflow; the paper-trading runtime does not depend on it.
