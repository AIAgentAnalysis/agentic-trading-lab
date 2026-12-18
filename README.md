# Agentic Trading Lab

Practise Indian equity paper trading with fictional prices and virtual rupees.
This repository contains an offline guide, two read-only Copilot roles and
a **Milestone 1 Python simulator** with a CLI, optional FastAPI routes and
PostgreSQL and SQLite test backends. It does not fetch prices, run autonomous
agents, connect to a broker or place orders.

## Opening this project on another PC

**On `wip/d2-d3-tools` start with [Gateway check 5.1](DEPLOYMENT.md#gateway-check-51).**
Use the [short Copilot prompt](DEPLOYMENT.md#start-here-on-the-preview).
Inside Docker the gateway reportedly became healthy. The open question is
whether the same running instance responds from WSL and native Windows.
Check its actual port mapping, WSL HTTP, then Windows HTTP and UI. Always
stop the isolated gateway. Only after those checks pass, verify worker
independence. See the [diagnosis and resource plan](docs/deployment-review.md#gateway-51-network-decision).
No account, provider, live data or full-stack startup is needed.

```text
Development (optional later): coding client <-> OmniRoute <-> approved API
Manual paper run:             Node-RED -> FastAPI -> Python -> PostgreSQL
Read-only review:             PostgreSQL -> Streamlit
```

Use the [workflow diagram](docs/lab-explorer.html#workflow) for the difference
between setup order and run order. Keep two remote branches: `main` for
the verified baseline and `wip/d2-d3-tools` for the next checks. The P1–P3
repairs are already in the preview. No additional checkout is needed for 5.1.

On `main`, D1 is the
implemented offline baseline: a one-shot Python worker and a private
PostgreSQL/pgvector service in [Compose](compose.yaml). The current
checkout is the authority for available files. Do not follow an old
prompt to implement D1 again. The local tools preview lives separately
on `wip/d2-d3-tools`; do not mix its overlay into the base deployment.

Read the [tool decisions](DEPLOYMENT.md#tool-choices-and-installation-locations)
or the [browser comparison table](docs/lab-explorer.html#tools).
For the full picture, open the [tool connection diagram](docs/lab-explorer.html#connections).
Compare Node-RED with n8n, trace a coding request through optional OmniRoute,
and select any tool to see its role. The [Windows one-pager](docs/windows-pc.html)
is a smaller host view, not the complete architecture.

**Other tasks, only when separately requested:**
Send the full commit ID and choose **one** prompt:

- [Verify D1](DEPLOYMENT.md#verify-d1) for an isolated ledger, restore and
  dated retrieval check on Ubuntu in WSL2 or native Linux.
- [Verify D0 only](DEPLOYMENT.md#verify-d0-only) to check this offline
  guide and exercise without installing or building anything.

**For the return trip:** the assistant fills a copy of the [report template](handoff/REPORT.template.txt)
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
PYTHONPATH=src python3 -B -m unittest discover -s tests -p 'test_milestone1.py' -v
PYTHONPATH=src python3 -B -m agentic_trading_lab run-example
```

```powershell
# Native Windows with the Python launcher (select your installed 3.12+ version)
$env:PYTHONPATH = "src"
py -3.13 -B -m unittest discover -s tests -p 'test_milestone1.py' -v
py -3.13 -B -m agentic_trading_lab run-example
```

The [tests](tests/test_milestone1.py) check the journal, retry and duplicate
event rules and invalid inputs. The optional macro check skips when local
data is absent. The CLI runs the same exercise twice in memory. Expect
`sqlite-test-only`, `SETTLED`, INR 94,988 after entry, INR 99,996 after exit,
net INR -4, `retry_idempotent_replay: true` and exactly two ledger events.
This does **not** verify PostgreSQL, restart recovery or API behaviour.

Full test discovery needs the pinned dependencies (including FastAPI,
HTTPX and the Prometheus client) and an isolated PostgreSQL database.
The optional [API](docs/local-service-api.md) uses PostgreSQL and
requires a local bearer token for runs and vault search. It is not started
by the D1 stack. Never share credentials or commit local configuration.

## Start the D1 offline worker

Follow the [D1 runbook](DEPLOYMENT.md#d1-deploy-the-offline-worker-with-docker-compose).
Use a separate test project for integration tests, restart and restore.
The working example requires the same run ID **and** snapshot hash on
retry. Never point integration tests at the working database.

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

OpenSpec is already configured. Copilot can read the [project rules](openspec/config.yaml),
[ledger requirements](openspec/specs/paper-ledger/spec.md) and
[retrieval requirements](openspec/specs/dated-retrieval/spec.md) directly.
No CLI or specific model is required. Do not reopen the archived D1 change.

Start with one bounded milestone at a time. OpenSpec is a planning and review
workflow; the paper-trading runtime does not depend on it.
