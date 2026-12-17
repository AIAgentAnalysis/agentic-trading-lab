# Agentic Trading Lab

Practise Indian equity paper trading with fictional prices and virtual rupees.
This starter has two read-only Copilot roles and a Markdown exercise. It does
not fetch prices, run autonomous agents, connect to a broker or place orders.

## Market data and paper trading

Read the [provider comparison and build guide](docs/market-data-and-paper-trading.md)
for Indian data fees, private-use restrictions, historical imports, model
training, forward testing and automated recovery. The [Sources view](docs/lab-explorer.html#sources)
summarises the choices. No account or purchase is needed to explore the design.

The local working copy has a one-time **2016–2025 Federal Reserve snapshot**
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

The [tool guide](docs/lab-explorer.html#tools) starts with our picks. Clear
filters for all alternatives. In the [system map](docs/lab-explorer.html#map),
press **Play loop** to trace a fictional day. The guide also covers sources,
memory, model evaluation, a dashboard, workspace setup and INR costs.
It works offline, saves nothing and does not train a model or access a feed.
External reference links need internet.

## Try it without installing anything

From a Windows PowerShell terminal:

```powershell
Set-Location E:\workspace\agentic-trading-lab
code -n .
```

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

The vault is a folder, not a database or server. On Windows, use **one** of these options:

- **VS Code:** built-in Markdown preview is enough for [the example](vault/Example.md) and private notes.
- **Obsidian for Windows (recommended for browsing linked lessons):** download the Windows installer from [Obsidian](https://obsidian.md/download), choose **Open folder as vault**, and select `E:\workspace\agentic-trading-lab\vault`. No WSL or Docker container is required.
- **Optional Linux / Docker in WSL2:** only needed if you prefer running the stack inside WSL2 or using the third-party [LinuxServer Obsidian image](https://docs.linuxserver.io/images/docker-obsidian/) (persist `/config` outside the repository, bind only `./vault` as `/vault`, publish HTTPS only on `127.0.0.1:3001:3001`, and configure authentication before use).

## What would require more software?

| Goal | Requirements |
| --- | --- |
| Simulate trades in code | Windows Python 3.13 (`venv`); PostgreSQL for checkpoints, ledger events and active model pointers. SQLite is optional for isolated unit tests only. |
| Analyse historical prices | Licensed history, Parquet and DuckDB for reproducible `snapshot_hash` research inputs. |
| Show a dashboard | Streamlit (`:8501`) reading committed PostgreSQL rows only. |
| Test numerical forecasts | pandas, NumPy and scikit-learn on earlier data only. Log comparisons in MLflow; test LightGBM as a challenger. |
| Automate and inspect runs | n8n (`:5678`) calls FastAPI (`:8000`), which runs LangGraph and the Python worker; Prometheus + Grafana monitor runtime health separately from MLflow. |
| Optional text & secondary brain | OmniRoute (`:20128`, replaceable by LiteLLM) separating private local (`Ollama` / `llama.cpp`) from approved public APIs; `PostgreSQL FTS + pgvector` over cutoff-safe lessons in `vault/`. Chat subscriptions (ChatGPT Go/Plus, Google AI Pro) do not grant API automation credits. |

None of these extras are required for the example. No broker API key, real
capital, or paid market feed is needed.
