# Local paper worker API

The API is a local control surface for the paper-only PostgreSQL worker. It does
not call a model provider, market-data service, or broker. The HTTP process
requires PostgreSQL and refuses to fall back to SQLite.

## Authentication and listener

Initialize missing local secrets with:

```bash
python3 scripts/init-d1-secrets.py
```

The worker reads the raw bearer token from
`.secrets/worker_api_token` through `WORKER_API_TOKEN_FILE`. The file is
ignored by Git. Do not paste the token into chat or commit it. The documented
Compose profile binds the API to `127.0.0.1:8000`; containers use its private
service name on the internal network. `GET /health` is unauthenticated for
health checks. Run and status routes require:

```
Authorization: Bearer <local token>
```

## Routes

- `GET /health` returns worker health and confirms `paper_only: true` and
  `live_orders_enabled: false`.
- `POST /runs` validates and settles a deterministic paper request in
  PostgreSQL. It accepts `run_id`, optional `snapshot_hash`, and a `trade`
  object containing `book`, `session`, `instrument`, `starting_cash`,
  `quantity`, `buy_fill`, `sell_fill`, `entry_charges`,
  `exit_charges`, `cutoff_ist`, `mode`, and `experiment_version`.
- `GET /runs/{run_id}` returns the durable result and ledger events.
- `GET /vault/search?query=...` searches the current locally indexed project vault
  through the read-only retrieval role and returns source path, revision hash,
  and passage content. It requires the same bearer token. This route does not
  apply historical availability or settlement filters. Do not feed it into replay.
- `GET /metrics` exports Prometheus metrics on the same listener, reachable
  on the private service network and the published API loopback address.
  The health endpoint reports process status; it is not a ledger read test.

A new request returns HTTP 201. Repeating the same `run_id` with identical
inputs returns HTTP 200 and `idempotent_replay: true`; it does not add ledger
events. Reusing the ID with different inputs returns HTTP 409. Missing or
incorrect bearer authentication returns HTTP 401; invalid inputs return
HTTP 422; an unknown status ID returns HTTP 404.

## Manual request and status check

For **P2 only**, after starting an isolated `workflow` profile's `api`
service (not Node-RED), run this example from the matching checkout root.
Use a fresh project for the first 201 response. The separate fictional
book avoids colliding with the CLI example. Repeating it later returns
200 even for the first submission. Never change the ID to bypass a conflict.
The example reads the token locally without printing it.

```python
import json
from pathlib import Path
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"
token = Path(".secrets/worker_api_token").read_text(encoding="utf-8").strip()
run_id = "paper-example-local-001"
payload = {
    "run_id": run_id,
    "snapshot_hash": "sha256:fictional-local-example",
    "trade": {
        "book": "paper-api-check-001",
        "session": "2026-12-17",
        "instrument": "EXAMPLE_EQ",
        "starting_cash": "100000",
        "quantity": 10,
        "buy_fill": "500",
        "sell_fill": "502",
        "entry_charges": "12",
        "exit_charges": "12",
        "cutoff_ist": "09:00",
        "mode": "exercise",
        "experiment_version": "milestone-1-fixture",
    },
}

def request(path, *, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Authorization": f"Bearer {token}"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(base + path, data=data, headers=headers, method=method)
    with urlopen(req) as response:
        return response.status, json.load(response)

first_code, created = request("/runs", method="POST", body=payload)
retry_code, retried = request("/runs", method="POST", body=payload)
get_code, status = request(f"/runs/{run_id}")
assert first_code in (200, 201) and retry_code == get_code == 200
assert created["idempotent_replay"] == (first_code == 200)
assert created["status"] == "SETTLED"
assert retried["idempotent_replay"] is True
assert status["run_id"] == run_id
assert created["events"] == retried["events"] == status["events"]
assert len(status["events"]) == 2 and status["cash_after_exit"] == "99996.00"
print({"first": first_code, "retry": retry_code, "status": get_code, "events": len(status["events"])})
```

The example uses fictional values and is safe to repeat with the same run ID.
Changing inputs for the same ID conflicts, as does reusing the same economic
event under a different ID. A new decision needs a genuinely distinct book,
session, instrument or decision key. The test suite covers the API contract
against both the test-only SQLite store and PostgreSQL; the deployed API itself
uses PostgreSQL only.
