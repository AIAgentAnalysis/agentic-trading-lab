# Indian equities: from market data to paper trading

**Decision guide · 16 December 2026 · One private user, cash equities, virtual INR.**
Start with daily decisions. A live feed means receiving prices as the market moves,
not sending orders. The [interactive guide](lab-explorer.html#sources) illustrates
the design; its charts and scores are fictional.

**Deploying a checkout?** Follow the [Windows and Linux handoff](../DEPLOYMENT.md)
for today's offline release. The [end-to-end diagram](lab-explorer.html#map)
and service contracts below describe later engineering work, not commands to
start a trading service. OpenSpec and coding assistants help develop the
software; neither is required during a market session.

## What to do first

1. **Spend ₹0 now.** Check the [fictional trade](../vault/Example.md) and the
   real [currency and rate snapshot](#what-was-collected) below. These let you
   test accounting, file import, missing values and dates. They cannot train an
   Indian share-price forecaster on their own.
2. **If you already use Angel One**, ask about private simulation and retention
   before opening another account. If you use **Groww**, resolve the use and
   history restrictions below *before* buying its API.
3. **If choosing a new account**, Upstox is the first choice for this specific
   lab. Its written policy covers retention, research and private virtual trading
   together. The API is free; the account is not necessarily cost-free. No
   Upstox account is connected here.
4. **If avoiding a brokerage account entirely**, obtain an exchange or specialist
   data licence covering the workflow. No free, no-login source was verified for
   both ten years of NSE/BSE stock bars and ongoing private paper fills. Public
   charts, free libraries and downloadable files do not confer those rights.

**Implemented:** the [D1 offline worker](../DEPLOYMENT.md#verify-d1) has
Compose packaging, a PostgreSQL/pgvector ledger and dated fictional retrieval.
Its [host exercise](../README.md#check-the-existing-python-worker) uses SQLite
only for testing. Current vault search is not a dated historical index.
**Still to prove:** recovery on the target host, reproducible market replay,
trained forecasts, unattended operation, forward simulation and model promotion.
An optional tools profile or an installed library is not evidence of any of these.

## Provider comparison

Published retail terms, not an account test or a quote. All six brokers require
a client account and API authorisation. The amounts are **data/API costs**, not
brokerage, demat maintenance (AMC), or simulated transaction costs. A request
window is how much you can ask for *at once*, not how far back a series goes.

| Provider | API price and account costs | History and live data | Verdict for this lab |
| --- | --- | --- | --- |
| **[Upstox](https://upstox.com/trading-api/)** | ₹0 API. [Charges](https://upstox.com/brokerage-charges/): opening listed free; processing fee possible. First-year AMC waived for new customers; regular non-BSDA AMC ₹300 + GST thereafter. Check basic-account eligibility. | [Daily](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) from Jan 2000, up to a decade per request. Minute/hour from Jan 2022. [Stream](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/) and [NSE_EQ/BSE_EQ identifiers](https://upstox.com/developer/api-documentation/instruments/). | **Preferred with account.** [Policy](https://upstox.com/developer/api-documentation/api-usage-policy/) explicitly permits personal historical/live analysis, long-term local storage, backtesting, ML and private paper trading. No redistribution, including free multi-user displays. |
| **[Angel One SmartAPI](https://www.angelone.in/knowledge-center/smartapi/detailed-introduction-to-smartapi)** | Official introduction describes free API and historical backtesting. [Charges](https://www.angelone.in/exchange-transaction-charges): first-year AMC free; regular non-BSDA ₹60 + GST per quarter after first trade that quarter. | NSE equity history and [WebSocket](https://www.angelone.in/knowledge-center/smartapi/making-sense-of-the-smartapi-documentation). Total depth, BSE equity coverage, request and stream caps not verified. | **Ask first.** Introduction mentions saving feeds for analysis. [Client terms](https://www.angelone.in/terms-and-conditions) refer to additional SmartAPI terms. Verify retention, ML, unattended access and private paper fills. |
| **[DhanHQ](https://docs.dhanhq.co/markdown/api/v2/feature-matrix.md)** | Trading APIs free, **Data ₹499/month**, Pro ₹999/month; verify tax at checkout. [Individual opening/AMC](https://dhan.co/pricing/) ₹0. | [Daily](https://docs.dhanhq.co/markdown/api/v2/historical-data/get-daily-historical.md) advertised since inception; [intraday](https://docs.dhanhq.co/markdown/api/v2/historical-data/get-intraday-historical.md) five years for active instruments, 90 days/request. [Live feed](https://docs.dhanhq.co/markdown/api/v2/live-market-feed.md) included on Data. | **Paid candidate, not cleared.** Standard Data covers these endpoints; no need for Pro. [Terms §§5, 7](https://dhan.co/download-centre-pdf/DhanHQ_terms_and_conditions.pdf) limit collection to integration with Dhan features. Obtain written confirmation for a standalone archive, ML and simulator before paying. |
| **[Groww](https://groww.in/trade-api)** | ₹499/month + taxes. [Opening and AMC](https://groww.in/pricing) ₹0. | Product card says **up to 3 months**; [replacement candle API](https://groww.in/trade-api/docs/curl/backtesting) says equities from **2020**, daily up to 180 days/request. [Snapshots](https://groww.in/trade-api/docs/curl/live-data) and [stream](https://groww.in/trade-api/docs/python-sdk/feed). | **Hold.** Neither description establishes 2016 coverage. [Terms](https://groww.in/terms-and-conditions) restrict algo connectivity to automating purchases/sales and include content/database restrictions. Confirm the exact data-only plan and uses in writing. |
| **[FYERS](https://fyers.in/products/api/)** | Standard ₹0, [Prime](https://fyers.in/prime) ₹499/month or ₹4,990/year + 18% GST. [Opening/AMC](https://fyers.in/pricing/) ₹0. | Standard daily from 2021, intraday from 2025, socket 100 symbols. Prime advertises 25+ years daily, 5+ intraday, 5,000 symbols. | **Exclude both.** [API terms](https://fyers.in/terms-and-conditions-api) expressly disallow paper and virtual trading with this data. Longer history does not change that. |
| **[Zerodha Kite](https://kite.trade/)** | Free Personal plan does not include this feed. Connect ₹500/month; account charges separate. | Connect includes historical candles and real-time WebSocket. Depth not assessed for this project. | **Exclude.** [Terms](https://kite.trade/terms/) prohibit using APIs and/or live data for virtual/mock trading apps. |
| **Exchange or independent vendor** | Ask [NSE](https://www.nseindia.com/static/market-data/eod-historical-data-subscription), [BSE](https://www.bseindia.com/) or [TrueData](https://www.truedata.in/pricing) for a written quote. No verified all-in tariff for this use. | Request historical cash-market files, identifiers, delistings, corporate actions and a separate live non-display entitlement (machine use). Verify the vendor's current exchange authorisation. | **Broker-independent, not licence-free.** A chart subscription is not a data API. Exchange pages did not establish permission for automated collection here. |

### What the collector can rely on

- **Upstox:** the free, [one-year Analytics Token](https://upstox.com/developer/api-documentation/analytics-token/)
  is read-only and covers history, quotes and WebSocket without a static IP for
  those categories. Prefer it to trading credentials. [Historical limits](https://upstox.com/developer/api-documentation/rate-limiting/):
  50/s, 500/min, 2,000/30 min; obey all three. For 1–15 minute candles request
  at most one month, larger minute/hour intervals one quarter. Normal feed: two
  connections per user, up to 5,000 keys for last-price-only LTPC subscriptions,
  2,000 LTPC keys in mixed mode. Check full-quote limits separately. The
  [sandbox](https://upstox.com/developer/api-documentation/sandbox/) is for API
  testing, not historical prices or evidence of fill quality.
- **Dhan:** [data limits](https://docs.dhanhq.co/markdown/api/v2.md) 5/s and
  100,000/day; quotes 1/s, up to 1,000 instruments/request. Daily end date is
  exclusive. Intraday intervals: 1, 5, 15, 25, 60 minutes. Up to five sockets
  with 5,000 instruments each. Check account permissions and token renewal.
- **Groww:** avoid the [deprecated endpoint](https://groww.in/trade-api/docs/curl/historical-data).
  Replacement limits: 30 days for 1–5 minute bars, 90 for 10–30 minutes,
  180 for hour through month. [API guide](https://groww.in/trade-api/docs/curl)
  lists live snapshots at 10/s and 300/min and a manually generated access
  token expiring daily at 06:00. Feed client: 1,000 instruments at a time.
  Verify renewal requirements before planning unattended runs.

**Cost example:** ₹499 × 12 = ₹5,988 before taxes; at 18% that would be
₹588.82/month or ₹7,065.84/year. Do not assume every quote excludes GST.
Recheck the account tariff, API terms and data scope before activation. No paid
alternative above was verified as a drop-in substitute with equivalent rights.

**Send this to a provider before enabling an uncertain feed:**

> May one individual use your NSE and BSE cash equity history and live quotes
> to run a private, unattended virtual-INR simulator with no real orders? May I
> keep raw and normalised data and backups long term, train numerical models,
> run backtests and display results only to myself? What survives cancellation?
> Are private VPS storage or third-party processing permitted separately?
> Please specify instrument history including delisted names, adjustments,
> request limits, read-only authentication, renewal and all fees including tax.

Until confirmed, keep those uses off. Assume **no** third-party access, including
raw prices in chat, AI APIs, hosted dashboards or cloud backups. A connection
from a server is not itself permission to store data there. Use only approved
devices and services. [SEBI's May 2024 circular](https://www.sebi.gov.in/sebi_data/attachdocs/may-2024/1716559553659.pdf)
addresses real-time data sharing. The [May 2026 update](https://www.sebi.gov.in/sebi_data/attachdocs/may-2026/1778242522289.pdf)
sets a 30-day lag from 1 July 2026 for the educational provisions it amends;
the special NISM exception is not a private-lab licence. Do not extend personal
use to a public platform.

## What was collected

**Source:** Board of Governors of the Federal Reserve System (US), downloaded
directly on 16 December 2026 UTC, no account. [Board public-domain notice](https://www.federalreserve.gov/disclaimer.htm)
requests attribution; use the original series metadata. No FRED data was used
to build the files. Intermediaries can have [separate restrictions](https://fred.stlouisfed.org/legal/)
including on model training. India's [Economic Survey table 9.3](https://www.indiabudget.gov.in/economicsurvey/doc/stat/tab9.3.pdf)
has monthly indices, not individual stock candles; not archived given the
[Ministry's reproduction policy](https://www.indiabudget.gov.in/website-policies.php).

The local directory `data/macro/2016-2025/` is deliberately ignored by Git.
Keep a separate backup. The linked source exports reproduce the query, not
necessarily this exact vintage if the Board revises data.

| File | Contents used | Numeric observations | Missing (`ND`) |
| --- | --- | ---: | ---: |
| [H10.csv](https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10&series=60f32914ab61dfab590e0e470153e3ae&lastobs=&from=01/01/2016&to=12/31/2025&filetype=csv&label=include&layout=seriescolumn&type=package) | Original 23-series export. `RXI_N.B.IN`, [INR per USD](https://www.federalreserve.gov/releases/h10/hist/dat00_in.htm) | 2,497 | 112 |
| [H15.csv](https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15&series=bf17364827e38702b42a58cf8eaa3f78&lastobs=&from=01/01/2016&to=12/31/2025&filetype=csv&label=include&layout=seriescolumn&type=package) | Original 11-series export. `RIFLGFCY10_N.B`, US 10-year constant-maturity Treasury yield, percent per year | 2,499 | 110 |
| `macro.csv` | `observation_date,inr_per_usd,us_treasury_10y_pct` | 2,489 dates with both | 120 dates missing one or both |

Each export has five metadata rows, then field names. Join the two named
columns on the observation date, preserve **all** dates, map `ND` to blank,
never zero. Verified 2,609 distinct weekdays from 2016-01-01 to 2025-12-31,
no duplicate dates, 102 rows with neither value, 8 FX-only and 10 yield-only.
First numeric pair: 2016-01-04 (66.5600, 2.24); last: 2025-12-31 (89.8400, 4.18).
These are US observation dates, **not** a calendar of Indian trading sessions.

To verify this local snapshot from the repository root, check that all three
files report `OK`:

```sh
cd data/macro/2016-2025 && sha256sum -c <<'CHECKSUMS'
2e5888d64320d1f6dffb55afb7b096c07dad3239ad4b427b47faab070b49e8d4  H10.csv
b8211c4c47d3aca7bb991bd8537e9e3fbfbd216bf751e0411cf2d1fa3240609e  H15.csv
f314fb3c2e055fcf3bb6430fbbc967bc6aed95c48fea238bc8ab8d82c7bdcae8  macro.csv
CHECKSUMS
```

**Not ready for historical forecasting as-is.** This is a later snapshot, not
the release-by-release record. [H.10](https://www.federalreserve.gov/releases/h10/)
normally publishes the previous week's observations Monday at 16:15 US Eastern
(next business day for a federal holiday). Friday's FX value is therefore
unavailable at 09:00 IST the following Monday. [H.15](https://www.federalreserve.gov/releases/h15/)
normally posts on US business days at 16:15 Eastern. Recover actual release
times and original vintages before using a series in a historical test. Until
then use it for exploration and import tests only, not a claimed result.

## Build one engine with two clocks

```text
Licensed history ──┐                      Node-RED → FastAPI → Python worker
Live observations ─┴→ adapter → validate → frozen files → Parquet + DuckDB
                                                ↓ as of 09:00 IST
PostgreSQL cases + dated notes → retrieve → features → model → forecast log
        ↑                                                      ↓
        └─ outcomes ← reconcile ← paper ledger ← simulate or skip ← risk
               ├→ Streamlit (read only)
               └→ MLflow experiments → shadow comparison → keep/switch/revert
```

### Run identity and model boundary

Keep `run_id`, `snapshot_hash`, cutoff and `evidence_ids` linked across future
stages. A retry is not a new economic event. Keep any future notification
outbox transactional with the originating record; a separate event bus is
unnecessary for one local worker. PostgreSQL owns balances, run state and
model pointers. Search indexes and Markdown drafts are derived, never the
authority for cash or promotion. Settlement must not wait for a note review.

If an approved reader is added, record the model, provider, route, schema
and evidence IDs. Pin the route for comparisons. Never route private
material to a hosted provider as a fallback. The development gateway
does not grant the worker access to models.

### 1. Acquire and validate before training

1. **Prove the adapter on a small slice.** Start with one month, one NSE
   listing and one BSE listing, then a known split, rename and delisting.
   Compare against independently permitted records. Require zero duplicate
   bars, no unexplained gaps, reconciled adjustments and documented open-price
   semantics. A provider's oldest date is not a guarantee of complete coverage.
2. **Backfill** daily data for 2023–25, 2022–25 or 2016–25, plus earlier
   feature warm-up. For each exchange, use the eligible membership *on each
   date*, with listings, exits, suspensions and ISIN/symbol changes. Keep
   venue, series, provider key and validity dates; a ticker or reusable token
   alone is not an identity. If historical membership is missing, call it a
   fixed-sample experiment, not an all-market result.
3. **Preserve evidence.** When permitted, save immutable source bytes, query
   without secrets, rights reference, retrieval time, checksum and schema
   version. Normalise to Parquet by venue/interval/year; query with DuckDB.
   Keep raw prices, split factors and dividend events separately. Never apply
   both adjusted returns and the same cash distribution.
4. **Check every batch.** Key bars by venue, instrument, interval, timestamp
   and revision. Check currency, non-negative volume, positive prices,
   `low <= min(open, close) <= max(open, close) <= high`, timezone and actual
   exchange sessions. Quarantine conflicts. Record observation, publication,
   effective and arrival times in UTC; display `Asia/Kolkata`. Never overwrite
   a past decision with a correction that arrived later.
5. **Update incrementally.** After close request new bars plus a short overlap
   for revisions. Advance the last-success marker only after validation and
   durable writes. Respect throttles and retry temporary failures with bounded
   backoff. On token expiry, stale data or missing required records, stop new
   entries and show the reason. Alert separately on unresolved open positions.
6. **Forward clock:** connect authorised read-only quotes or a stream, monitor
   heartbeats, deduplicate events and reconcile gaps after reconnect. Never
   replace a missed real-time decision with a backfilled success. Daily files
   can score a previously timestamped forecast later; they cannot demonstrate
   a timely executable quote. No order adapter is needed.

### 2. Define a forecast, not a trading instruction

At 09:00 IST on regular session **D**, predict the probability that the next
eligible session's official opening price will exceed today's opening price:
`y_D = 1[open(D+1) > open(D)]`. Both prices are unknown. Exclude or explicitly
adjust non-comparable corporate-action pairs under a rule fixed in advance.
Do not turn an absent open into a loss. A label becomes available only when
both valid prices have arrived. At **09:00 on D+1**, that morning's open is
still unknown, so yesterday's forecast cannot yet be a training example.

| Test in order | What it contributes |
| --- | --- |
| Historical frequency | Fraction of eligible prior labels that rose. The minimum probability benchmark. |
| Logistic regression (scikit-learn) | Learns a weighted combination of past 1/5/20-session returns, trailing volatility, volume relative to its prior average and sector-relative strength. Converts the score to a probability. |
| One new input family at a time | Dated earnings surprises and filings; RBI/Fed announcements, INR, oil, yields, global closes; licensed news or policy events. Compare on the same instruments and dates. A US close is eligible only after publication and receipt in Indian time. |
| Memory experiment | Retrieve similar **settled** cases in PostgreSQL, including errors and skips. Compare with and without prior mean forecast error and sample count. Markdown records evidence and objections; NetworkX can suggest dated sector links, not causal facts. |
| LightGBM challenger | Trees can learn interactions such as rising oil combined with a weaker rupee. Compare against the simpler model with the same evidence and costs. Keep the simpler model when improvement is uncertain. |

No local language model is needed. Optional approved retrieval-assisted text
analysis should return event type, timestamp, source ID and uncertainty, not
prices or orders. Do not let a modern model's knowledge of later events leak
into historical features. Keep such analysis forward-only if this cannot be ruled out.

#### Retrieval from the first build

Start with a small **fictional** corpus in D1 alongside the journal. Design
for retrieval-augmented generation (RAG) now; the offline test is still
useful without generation. [Obsidian](https://help.obsidian.md/data-storage)
edits Markdown files. It is neither a vector database nor an AI service.

1. **Capture.** Index only permitted notes and filings. Split by section,
   retaining the issuer ID, source, revision, publication and first-seen
   times, document hash, heading and evidence ID. Keep dated versions:
   today's rewrite of last year's note was not available last year.
2. **Filter before ranking.** Apply permissions, issuer, trading horizon,
   availability cutoff and revision rules to **both** search paths. Only
   index eligible lessons for retrieval, never drafts. Require
   `available_from < cutoff` for the version used, with availability no
   earlier than publication, receipt and eligibility. Past decisions must
   have settled before the cutoff. Exact prices and balances
   come from structured records, not from a generated answer.
3. **Compare two searches.** Use PostgreSQL full-text search for exact
   terms and identifiers with explicit identifier filters. For meaning,
   test [pgvector hybrid search](https://github.com/pgvector/pgvector#hybrid-search)
   in the same database. For example, “weaker rupee” might retrieve
   “higher dollar-denominated lease costs” even without matching words.
   Merge the two ranked lists with reciprocal rank fusion, which rewards
   high ranks without assuming the scores have the same scale. Test a
   reranker only if the best evidence still lands too low.
4. **Separate model permissions.** pgvector stores and compares vectors;
   it does not create them. No local language model is required. Without
   an approved embedding service, use text search and label it as such.
   Hand-written test vectors can check the plumbing, not semantic quality.
   If permitted, evaluate embeddings on real query languages, company
   aliases and financial terminology. Version the model, dimensions and
   chunking rules. Re-embed into a separate index when changing models;
   never compare vectors from different embedding spaces.
5. **Generate only if separately authorised.** Pass only eligible excerpts
   and IDs to the reader. Require verifiable citations, abstain on missing
   evidence, and keep the output out of accounting and risk policy.
   If no reader is authorised, return ranked passages without a summary.
6. **Evaluate before using in forecasts.** Use fixed questions with known
   relevant documents, including a late filing, ambiguous company name and
   no-answer case. Compare text-only, vector-only and hybrid retrieval on
   recall at five, citation correctness, 95th-percentile latency and cost.
   Require zero restricted or future passages. In D2 compare forecasts
   with and without retrieved context on the same unseen sessions. Better
   search is not evidence of better returns.

For multi-hop questions such as *oil → airline costs → hedged exposure*,
store dated, sourced edges in PostgreSQL and construct the eligible graph
with NetworkX. Compare graph-assisted retrieval to hybrid search on those
questions before adding a graph database. Graph-based retrieval does not
require a specific GraphRAG product.

### 3. Replay without future knowledge

For the ten-year illustration, **train 2017 Q4–2019 Q3, tune 2019 Q4, test
2020 Q1**. Advance one quarter and repeat. Use eight training quarters for
four or ten years, four for three years; reserve 2025 for one final check.
Use COVID and the 2022 invasion as *evaluation periods*, not future-aware
flags. The shorter windows cannot test their onset with adequate prior data.

```text
for each chronological fold before the reserved year:
    keep all instruments on the same date together
    construct each row from evidence available at that row's cutoff
    purge overlapping horizons and labels not known before each boundary
    fit imputation, scaling, feature selection and model on training only
    select settings on tuning dates; calibrate on separate earlier predictions
    freeze model, thresholds, fees and risk policy before test
    for each test session in order:
        append only previously available outcomes to this book's memory
        freeze snapshot; retrieve eligible cases; predict and timestamp
        check risk; record hypothetical order or reason for skipping
        reveal subsequent prices in time order; simulate eligible fills
        score all valid forecasts, including skips, once labels arrive
    log data hashes, model, settings, failed trials and results in MLflow
```

In replay use documented historical availability and a declared ingestion
delay; never pretend today's download arrived years ago. In forward operation
require both publication and actual receipt by cutoff. If historical
availability cannot be established, exclude the input. Once the procedure
is fixed, evaluate the sealed year once. If it influenced the design, obtain
new untouched dates. Replay intervening dates separately, then start a fresh
virtual book with zero positions; never carry over simulated profits.

### 4. Convert probabilities into accountable paper decisions

- **Expected net INR** = `quantity × (p × mean_gain − (1 − p) × mean_loss) − round_trip_cost`.
  Estimate positive gain and non-negative loss magnitudes per share from past
  eligible observations only. For example, `10 × (0.60 × ₹5 − 0.40 × ₹3) − ₹24`
  is **−₹6**. Skip despite a 60% rise probability. Require an extra margin for
  uncertainty and estimate costs using information available before entry.
- Cap each position, sector exposure, turnover and total drawdown under a
  versioned, non-editable policy. Start long-only, whole shares, no leverage,
  sufficient settled cash. Missing prices, limits or costs mean **skip**.
  Reserve for price gaps; recheck affordability at the actual simulated fill.
- Forecasting the open is **not** a guarantee of filling there. Simulate only
  after a decision using eligible quotes, liquidity, price bands, spread and
  slippage. Model partial or absent fills. With daily bars only, label a next-open
  approximation explicitly and stress it. Respect dated settlement and sell
  eligibility; if exit is blocked, keep the holding and risk visible.
- Book dated brokerage, exchange fees, STT, GST, stamp duty, SEBI and applicable
  depository fees once. Keep prediction labels separate from cash flows.
  Reconcile settled/unsettled cash, shares and marked equity after each event.
  The fictional fixture must yield ₹1,00,000 → ₹94,988 plus 10 shares → ₹99,996.

### 5. Automate, observe and recover

Node-RED is the **one** scheduler. It calls private FastAPI `POST /runs` with
run ID, session, cutoff, mode, book and experiment version. Poll `GET /runs/{id}`.
The Python worker checkpoints each stage. Persist pause/resume/cancel requests
and check them between stages. Reject changed inputs under the same ID.
Use a PostgreSQL transaction and a unique economic event key (book, session,
instrument, decision and fill sequence) so a retry cannot spend twice, even
after a crash. Only the simulator writes accounting entries. SQLite is an
isolated test option, not a second operational ledger.

Streamlit reads committed forecasts, reasons for skips, data age, costs,
unresolved positions, net performance and drawdown. Add Prometheus → Grafana
for stale feeds, failed jobs and latency when unattended. Prefer
[Docker Compose for supported services](../DEPLOYMENT.md#what-goes-inside-docker)
from D1, with persistent storage and tested backups. Move to a VPS only if data rights
and availability justify it.

**Example automatic acceptance policy, not a validated trading rule:** record
outcomes daily; queue at most one challenger per monthly review. Run separate
current and challenger books on identical dates. Pre-register one evaluation
window of at least 120 new sessions and 30 completed trades per active book;
those counts alone do not prove significance. Require all of the following:

- No future-data, duplicate-fill, risk or reconciliation failures.
- Lower mean Brier score `mean((p − y)²)` than the current model and frequency
  baseline, with a paired 95% interval for the improvement above zero. Resample
  blocks of consecutive sessions, keeping all stocks for each day together.
  Check calibration: predictions near 60% should rise about 60% of the time.
- Better net return than the current book after costs and a doubled-slippage
  stress, no worse peak-to-trough drawdown, and compliance with fixed turnover
  and exposure caps. Also report cash, buy-and-hold and crisis-period results.

If uncertain, keep the current version. Count rejected trials; limit repeated
testing and require new evidence for the next candidate. Switch only between
runs. On a policy breach, pause new entries, preserve existing positions and
reconcile; revert to the previous validated version only if inputs are sound.
Learning may change a model, **never** its own limits or the paper-only boundary.
