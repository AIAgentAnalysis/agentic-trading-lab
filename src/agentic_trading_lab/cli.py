"""CLI entrypoint for the preserved Milestone 1 tools and D1 worker."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import sys

from .db_config import connection_dsn, read_secret
from .macro import inspect_macro_csv
from .migration_runner import applied_migrations, migrate_database
from .models import RunRequest
from .retrieval import load_markdown_fixtures, search_evidence, session_cutoff_ist
from .vault_index import index_vault_notes, search_vault_notes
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


def _vector_arg(value: str | None) -> list[float] | None:
    if value is None:
        return None
    try:
        return [float(item.strip()) for item in value.split(",")]
    except ValueError as exc:
        raise ValueError("Vector must be a comma-separated list of numbers.") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentic-lab",
        description="Agentic Trading Lab paper worker (paper only, no live orders).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_ex = sub.add_parser("run-example", help="Run the preserved example twice to verify idempotency.")
    run_ex.add_argument("--run-id", default="example-run-001")
    run_ex.add_argument("--example", type=Path, default=Path("vault/Example.md"))
    run_ex.add_argument("--database-url", default=None)
    run_ex.add_argument("--sqlite-test-path", default=":memory:")

    paper = sub.add_parser("paper-run", help="Run the fictional example with the required PostgreSQL ledger.")
    paper.add_argument("--run-id", default="d1-example-run-001")
    paper.add_argument("--example", type=Path, default=Path("vault/Example.md"))
    paper.add_argument("--database-url", default=None)
    paper.add_argument("--snapshot-hash", default=None)

    migrate_cmd = sub.add_parser("migrate", help="Apply ordered PostgreSQL schema migrations.")
    migrate_cmd.add_argument("--database-url", default=None)

    vault_cmd = sub.add_parser("index-vault", help="Index Markdown from an explicit read-only vault path.")
    vault_cmd.add_argument("--vault-path", type=Path, required=True)
    vault_cmd.add_argument("--vault-id", default="project")
    vault_search = sub.add_parser("search-vault", help="Search indexed project-vault notes.")
    vault_search.add_argument("--query", required=True)
    vault_search.add_argument("--vault-id", default="project")
    vault_search.add_argument("--limit", type=int, default=10)

    fixture_cmd = sub.add_parser("load-fixtures", help="Load only the fictional evidence fixtures.")
    fixture_cmd.add_argument("--fixtures-dir", type=Path, default=Path("fixtures/evidence"))
    fixture_cmd.add_argument("--database-url", default=None)

    retrieve = sub.add_parser("retrieve", help="Search approved evidence as of a timezone-aware cutoff.")
    retrieve.add_argument("--query", required=True)
    retrieve.add_argument("--as-of", default=None, help="ISO timestamp including timezone.")
    retrieve.add_argument("--session", default=None, help="Market session date YYYY-MM-DD.")
    retrieve.add_argument("--cutoff-ist", default=None, help="Local market cutoff time combined with --session in Asia/Kolkata.")
    retrieve.add_argument("--role", default="paper_analyst")
    retrieve.add_argument("--issuer-id", required=True, help="Exact issuer ID or GLOBAL for issuer-wide evidence.")
    retrieve.add_argument("--trading-horizon", required=True, help="Evidence horizon, e.g. next_session.")
    retrieve.add_argument("--evidence-id", default=None, help="Optional exact evidence ID filter.")
    retrieve.add_argument("--vector", default=None, help="Optional synthetic D1 vector: three comma-separated numbers.")
    retrieve.add_argument("--limit", type=int, default=10)
    retrieve.add_argument("--database-url", default=None)

    check_macro = sub.add_parser("check-macro", help="Validate data/macro/2016-2025/macro.csv.")
    check_macro.add_argument("--path", type=Path, default=Path("data/macro/2016-2025/macro.csv"))

    serve = sub.add_parser("serve", help="Start the optional FastAPI worker (not exposed by D1 Compose).")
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

    if args.command == "migrate":
        admin_dsn = args.database_url or connection_dsn("ADMIN_DB")
        ledger_password = read_secret("LEDGER_DB_PASSWORD")
        retrieval_password = read_secret("RETRIEVAL_DB_PASSWORD")
        vault_index_password = read_secret("VAULT_INDEX_DB_PASSWORD", required=False)
        dashboard_password = read_secret("DASHBOARD_DB_PASSWORD", required=False)
        mlflow_password = read_secret("MLFLOW_DB_PASSWORD", required=False)
        applied = migrate_database(
            admin_dsn,
            ledger_password=ledger_password,
            retrieval_password=retrieval_password,
            vault_index_password=vault_index_password,
            dashboard_password=dashboard_password,
            mlflow_password=mlflow_password,
        )
        print(json.dumps({"applied": applied, "current": applied_migrations(admin_dsn)}, indent=2))
        return 0

    if args.command == "paper-run":
        dsn = args.database_url or connection_dsn("LEDGER_DB")
        store = _build_store(dsn, None)
        service = PaperLedgerService(store)
        trade = load_example_fixture(args.example)
        request = RunRequest(
            run_id=args.run_id,
            trade=trade,
            snapshot_hash=args.snapshot_hash,
        )
        result = service.execute_run(request)
        print(json.dumps({
            "backend": service.backend_name,
            "run": result.to_dict(),
            "ledger_event_count": service.count_events(args.run_id),
            "checkpoints": service.list_checkpoints(args.run_id),
        }, indent=2))
        return 0

    if args.command == "index-vault":
        dsn = connection_dsn("VAULT_INDEX_DB")
        result = index_vault_notes(dsn, args.vault_path, args.vault_id)
        print(json.dumps({
            "vault_id": args.vault_id,
            "vault_path": str(args.vault_path.resolve()),
            **result.__dict__,
        }, indent=2))
        return 0

    if args.command == "search-vault":
        dsn = connection_dsn("RETRIEVAL_DB")
        results = search_vault_notes(dsn, args.query, vault_id=args.vault_id, limit=args.limit)
        print(json.dumps({"vault_id": args.vault_id, "results": results}, indent=2))
        return 0

    if args.command == "load-fixtures":
        admin_dsn = args.database_url or connection_dsn("ADMIN_DB")
        loaded = load_markdown_fixtures(admin_dsn, args.fixtures_dir)
        print(json.dumps({"loaded_or_verified": loaded, "fixture_dir": str(args.fixtures_dir)}, indent=2))
        return 0

    if args.command == "retrieve":
        dsn = args.database_url or connection_dsn("RETRIEVAL_DB")
        try:
            if args.as_of:
                if args.session or args.cutoff_ist:
                    parser.error("Use either --as-of or --session with --cutoff-ist.")
                as_of = datetime.fromisoformat(args.as_of)
            elif args.session and args.cutoff_ist:
                as_of = session_cutoff_ist(args.session, args.cutoff_ist)
            else:
                parser.error("Provide --as-of or both --session and --cutoff-ist.")
            vector = _vector_arg(args.vector)
            results = search_evidence(
                dsn, args.query, as_of, issuer_id=args.issuer_id,
                trading_horizon=args.trading_horizon, role=args.role,
                evidence_id=args.evidence_id, vector=vector, limit=args.limit
            )
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps({"query": args.query, "as_of": as_of.isoformat(), "results": results}, indent=2))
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
