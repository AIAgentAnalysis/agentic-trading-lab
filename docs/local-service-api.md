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
- `GET /vault/search?query=...` searches the locally indexed project vault
  through the read-only retrieval role and returns source path, revision hash,
  and passage content. It requires the same bearer token.
- `GET /metrics` exports Prometheus metrics on the private service network.

A new request returns HTTP 201. Repeating the same `run_id` with identical
inputs returns HTTP 200 and `idempotent_replay: true`; it does not add ledger
events. Reusing the ID with different inputs returns HTTP 409. Missing or
incorrect bearer authentication returns HTTP 401; invalid inputs return
HTTP 422; an unknown status ID returns HTTP 404.

## Manual request and status check

After starting the API profile from the local deployment guide, run this
Python example from the repository root. It reads the token file directly and
does not print the token or put it in process arguments.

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
        "book": "paper-exercise",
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
        return json.load(response)

created = request("/runs", method="POST", body=payload)
retried = request("/runs", method="POST", body=payload)
status = request(f"/runs/{run_id}")
assert created["status"] == "SETTLED"
assert retried["idempotent_replay"] is True
assert status["run_id"] == run_id
assert len(status["events"]) == 2
print({"created": created["status"], "retry": retried["idempotent_replay"], "events": len(status["events"])})
```

The example uses fictional values and is safe to repeat with the same run ID.
Use a new ID when changing inputs. The test suite covers the same API contract
against both the test-only SQLite store and PostgreSQL; the deployed API itself
uses PostgreSQL only.
