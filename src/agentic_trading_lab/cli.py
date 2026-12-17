"""CLI entrypoint for Milestone 1 verification and localhost FastAPI startup."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from .macro import inspect_macro_csv
from .models import RunRequest
from .service import PaperLedgerService
from .simulator import load_example_fixture
from .storage import PostgresLedgerStore, SQLiteTestLedgerStore


def _build_store(dsn: str | None, sqlite_path: str | None):
    if dsn:
        store = PostgresLedgerStore(dsn)
    else:
        store = SQLiteTestLedgerStore(sqlite_path or ":memory:")
    store.initialize()
    return store


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentic-lab",
        description="Agentic Trading Lab Milestone 1 CLI (paper only, no live orders).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_ex = sub.add_parser("run-example", help="Run vault/Example.md twice to verify idempotency.")
    run_ex.add_argument("--run-id", default="example-run-001")
    run_ex.add_argument("--example", type=Path, default=Path("vault/Example.md"))
    run_ex.add_argument("--database-url", default=None)
    run_ex.add_argument("--sqlite-test-path", default=":memory:")

    check_macro = sub.add_parser("check-macro", help="Validate data/macro/2016-2025/macro.csv.")
    check_macro.add_argument("--path", type=Path, default=Path("data/macro/2016-2025/macro.csv"))

    serve = sub.add_parser("serve", help="Start localhost FastAPI worker (requires .[api]).")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)

    if args.command == "run-example":
        store = _build_store(args.database_url, args.sqlite_test_path)
        service = PaperLedgerService(store)
        trade = load_example_fixture(args.example)
        req = RunRequest(run_id=args.run_id, trade=trade)
        first = service.execute_run(req)
        second = service.execute_run(req)
        output = {
            "backend": service.backend_name,
            "first_run": first.to_dict(),
            "retry_idempotent_replay": second.idempotent_replay,
            "ledger_event_count_after_retry": service.count_events(args.run_id),
            "checkpoints": service.list_checkpoints(args.run_id),
        }
        print(json.dumps(output, indent=2))
        if hasattr(store, "close"):
            store.close()
        return 0

    if args.command == "check-macro":
        summary = inspect_macro_csv(args.path)
        print(json.dumps(asdict(summary), indent=2))
        return 0

    if args.command == "serve":
        import uvicorn  # type: ignore[import-not-found]
        from .api import create_app

        app = create_app()
        uvicorn.run(app, host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
