"""Real-PostgreSQL D1 acceptance tests (skipped when D1 credentials are absent)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
from importlib.resources import files
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
import uuid

from fastapi.testclient import TestClient
from agentic_trading_lab.api import create_app
from agentic_trading_lab.db_config import connection_dsn, read_secret
from agentic_trading_lab.migration_runner import MigrationError, applied_migrations, migrate_database
from agentic_trading_lab.models import RunRequest
from agentic_trading_lab.retrieval import load_markdown_fixtures, search_evidence, session_cutoff_ist
from agentic_trading_lab.vault_index import index_vault_notes, search_vault_notes
from agentic_trading_lab.service import PaperLedgerService
from agentic_trading_lab.simulator import IdempotencyConflictError, InsufficientCashError, load_example_fixture
from agentic_trading_lab.storage import PostgresLedgerStore


try:
    import psycopg
except ImportError:
    psycopg = None


class PostgresD1AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if psycopg is None:
            raise unittest.SkipTest("psycopg is unavailable outside the D1 worker image.")
        try:
            cls.admin_dsn = connection_dsn("ADMIN_DB")
            cls.writer_dsn = connection_dsn("LEDGER_DB")
            cls.reader_dsn = connection_dsn("RETRIEVAL_DB")
            cls.dashboard_dsn = connection_dsn("DASHBOARD_DB")
            cls.mlflow_dsn = connection_dsn("MLFLOW_DB")
            cls.ledger_password = read_secret("LEDGER_DB_PASSWORD")
            cls.retrieval_password = read_secret("RETRIEVAL_DB_PASSWORD")
            cls.vault_index_password = read_secret("VAULT_INDEX_DB_PASSWORD", required=False)
        except RuntimeError as exc:
            raise unittest.SkipTest(f"D1 database credentials are not configured: {exc}") from exc
        cls.fixtures_dir = Path("fixtures/evidence")
        load_markdown_fixtures(cls.admin_dsn, cls.fixtures_dir)
        cls.example = load_example_fixture(Path("vault/Example.md"))

    def _request(self, *, run_id: str | None = None, book: str | None = None) -> RunRequest:
        token = uuid.uuid4().hex[:10]
        trade = replace(
            self.example,
            book=book or f"d1-test-{token}",
            instrument=f"FIC-{token.upper()}",
        )
        return RunRequest(run_id=run_id or f"d1-test-{token}", trade=trade)

    def _service(self) -> PaperLedgerService:
        store = PostgresLedgerStore(self.writer_dsn)
        store.initialize()
        return PaperLedgerService(store)

    def test_postgres_accounting_and_identical_retry(self) -> None:
        request = replace(self._request(), snapshot_hash="sha256:fictional-snapshot")
        service = self._service()
        first = service.execute_run(request)
        second = service.execute_run(request)
        self.assertEqual(first.cash_after_entry, Decimal("94988.00"))
        self.assertEqual(first.shares_after_entry, 10)
        self.assertEqual(first.cash_after_exit, Decimal("99996.00"))
        self.assertEqual(first.shares_after_exit, 0)
        self.assertEqual(first.gross_pnl, Decimal("20.00"))
        self.assertEqual(first.total_charges, Decimal("24.00"))
        self.assertEqual(first.net_pnl, Decimal("-4.00"))
        self.assertEqual(first.snapshot_hash, "sha256:fictional-snapshot")
        self.assertEqual(second.snapshot_hash, "sha256:fictional-snapshot")
        self.assertEqual(first.events[0].to_dict()["event_key"], list(first.events[0].economic_key()))
        self.assertEqual(len(first.events), 2)
        self.assertTrue(second.idempotent_replay)
        self.assertEqual(service.count_events(request.run_id), 2)

    def test_authenticated_api_persists_run_and_retry_in_postgres(self) -> None:
        request = self._request()
        api = TestClient(create_app(self._service(), api_token="test-integration-token"))
        payload = {
            "run_id": request.run_id,
            "snapshot_hash": "sha256:api-integration",
            "trade": request.trade.canonical_dict(),
        }
        headers = {"Authorization": "Bearer test-integration-token"}
        self.assertEqual(api.post("/runs", json=payload).status_code, 401)
        first = api.post("/runs", json=payload, headers=headers)
        second = api.post("/runs", json=payload, headers=headers)
        status = api.get(f"/runs/{request.run_id}", headers=headers)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertTrue(second.json()["idempotent_replay"])
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["snapshot_hash"], "sha256:api-integration")
        self.assertEqual(self._service().count_events(request.run_id), 2)

    def test_api_rejects_changed_inputs_and_missing_authentication(self) -> None:
        request = self._request()
        api = TestClient(create_app(self._service(), api_token="test-conflict-token"))
        payload = {
            "run_id": request.run_id,
            "snapshot_hash": "sha256:api-conflict",
            "trade": request.trade.canonical_dict(),
        }
        headers = {"Authorization": "Bearer test-conflict-token"}

        unauthenticated = api.post("/runs", json=payload)
        first = api.post("/runs", json=payload, headers=headers)
        changed_payload = {
            **payload,
            "trade": {**payload["trade"], "buy_fill": "501"},
        }
        changed = api.post("/runs", json=changed_payload, headers=headers)

        self.assertEqual(unauthenticated.status_code, 401)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(changed.status_code, 409)
        self.assertEqual(self._service().count_events(request.run_id), 2)

    def test_concurrent_identical_submission_creates_one_settlement(self) -> None:
        request = self._request()
        barrier = threading.Barrier(2)

        def submit() -> object:
            service = self._service()
            barrier.wait(timeout=10)
            return service.execute_run(request)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: submit(), range(2)))
        self.assertEqual({result.input_hash for result in results}, {request.input_hash()})
        self.assertEqual(sum(1 for result in results if result.idempotent_replay), 1)
        self.assertEqual(self._service().count_events(request.run_id), 2)

    def test_changed_run_id_and_reused_economic_key_are_conflicts(self) -> None:
        request = self._request()
        service = self._service()
        original = service.execute_run(request)
        changed_trade = replace(request.trade, sell_fill=Decimal("505"))
        with self.assertRaises(IdempotencyConflictError):
            service.execute_run(RunRequest(run_id=request.run_id, trade=changed_trade))
        second_id = RunRequest(run_id=f"{request.run_id}-different", trade=request.trade)
        with self.assertRaises(IdempotencyConflictError):
            service.execute_run(second_id)
        self.assertEqual(service.get_run(request.run_id).input_hash, original.input_hash)
        self.assertIsNone(service.get_run(second_id.run_id))
        self.assertEqual(service.count_events(request.run_id), 2)

    def test_insufficient_cash_writes_nothing(self) -> None:
        request = self._request()
        broke = replace(request.trade, starting_cash=Decimal("5011.99"))
        service = self._service()
        with self.assertRaises(InsufficientCashError):
            service.execute_run(RunRequest(run_id=request.run_id, trade=broke))
        self.assertIsNone(service.get_run(request.run_id))
        self.assertEqual(service.count_events(request.run_id), 0)

    def test_failure_mid_settlement_rolls_back_and_retry_recovers(self) -> None:
        request = self._request()
        with psycopg.connect(self.admin_dsn) as conn, conn.cursor() as cur:
            cur.execute(
                """
                CREATE OR REPLACE FUNCTION public.d1_test_fail_checkpoint()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    RAISE EXCEPTION 'injected D1 test failure';
                END
                $$
                """
            )
            cur.execute(
                """
                CREATE TRIGGER d1_test_fail_checkpoint
                BEFORE INSERT ON run_checkpoints
                FOR EACH ROW EXECUTE FUNCTION public.d1_test_fail_checkpoint()
                """
            )
        service = self._service()
        try:
            with self.assertRaises(psycopg.Error):
                service.execute_run(request)
            self.assertIsNone(service.get_run(request.run_id))
            self.assertEqual(service.count_events(request.run_id), 0)
        finally:
            with psycopg.connect(self.admin_dsn) as conn, conn.cursor() as cur:
                cur.execute("DROP TRIGGER IF EXISTS d1_test_fail_checkpoint ON run_checkpoints")
                cur.execute("DROP FUNCTION IF EXISTS public.d1_test_fail_checkpoint()")
        recovered = service.execute_run(request)
        self.assertTrue(recovered.reconciled)
        self.assertEqual(service.count_events(request.run_id), 2)

    def test_migrations_are_repeatable_and_reject_changed_history(self) -> None:
        self.assertEqual(
            migrate_database(
                self.admin_dsn,
                ledger_password=self.ledger_password,
                retrieval_password=self.retrieval_password,
                vault_index_password=self.vault_index_password,
                dashboard_password=read_secret("DASHBOARD_DB_PASSWORD", required=False),
                mlflow_password=read_secret("MLFLOW_DB_PASSWORD", required=False),
            ),
            [],
        )
        self.assertEqual(
            applied_migrations(self.admin_dsn),
            [
                "0001_ledger.sql",
                "0002_dated_retrieval.sql",
                "0003_snapshot_and_availability.sql",
                "0004_issuer_horizon.sql",
                "0005_vector_version.sql",
                "0006_vault_note_index.sql",
                "0007_dashboard_mlflow_roles.sql",
            ],
        )
        source = Path(str(files("agentic_trading_lab").joinpath("migrations"))) / "0001_ledger.sql"
        with tempfile.TemporaryDirectory() as temp:
            changed = Path(temp) / source.name
            changed.write_text(source.read_text(encoding="utf-8") + "\n-- changed\n", encoding="utf-8")
            with self.assertRaises(MigrationError):
                migrate_database(
                    self.admin_dsn,
                    ledger_password=self.ledger_password,
                    retrieval_password=self.retrieval_password,
                    migration_dir=Path(temp),
                )

    def test_migration_failure_rolls_back_the_unapplied_migration(self) -> None:
        source = Path(str(files("agentic_trading_lab").joinpath("migrations")))
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            shutil.copy(source / "0001_ledger.sql", target / "0001_ledger.sql")
            shutil.copy(source / "0002_dated_retrieval.sql", target / "0002_dated_retrieval.sql")
            shutil.copy(source / "0003_snapshot_and_availability.sql", target / "0003_snapshot_and_availability.sql")
            shutil.copy(source / "0004_issuer_horizon.sql", target / "0004_issuer_horizon.sql")
            shutil.copy(source / "0005_vector_version.sql", target / "0005_vector_version.sql")
            shutil.copy(source / "0006_vault_note_index.sql", target / "0006_vault_note_index.sql")
            shutil.copy(source / "0007_dashboard_mlflow_roles.sql", target / "0007_dashboard_mlflow_roles.sql")
            (target / "0008_test_failure.sql").write_text(
                "CREATE TABLE public.d1_migration_rollback_probe (id INTEGER);\nINVALID D1 SQL;\n",
                encoding="utf-8",
            )
            with self.assertRaises(psycopg.Error):
                migrate_database(
                    self.admin_dsn,
                    ledger_password=self.ledger_password,
                    retrieval_password=self.retrieval_password,
                    migration_dir=target,
                )
        with psycopg.connect(self.admin_dsn) as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.d1_migration_rollback_probe')")
            self.assertIsNone(cur.fetchone()[0])
            cur.execute("SELECT 1 FROM schema_migrations WHERE migration_name = '0008_test_failure.sql'")
            self.assertIsNone(cur.fetchone())

    def test_project_vault_index_is_idempotent_and_reader_is_read_only(self) -> None:
        try:
            writer_dsn = connection_dsn("VAULT_INDEX_DB")
        except RuntimeError as exc:
            self.skipTest(f"Vault index credentials are not configured: {exc}")
        with tempfile.TemporaryDirectory() as temp:
            vault = Path(temp) / "project"
            vault.mkdir()
            source = vault / "lesson.md"
            source.write_text("# Local lesson\nKeep paper decisions evidence-backed.\n", encoding="utf-8")
            from hashlib import sha256
            source_hash = sha256(source.read_bytes()).hexdigest()
            vault_id = f"test-{uuid.uuid4().hex}"
            first = index_vault_notes(writer_dsn, vault, vault_id)
            second = index_vault_notes(writer_dsn, vault, vault_id)
            self.assertEqual((first.inserted, first.updated, first.unchanged), (1, 0, 0))
            self.assertEqual((second.inserted, second.updated, second.unchanged), (0, 0, 1))
            results = search_vault_notes(self.reader_dsn, "paper evidence", vault_id=vault_id)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["source_path"], "lesson.md")
            self.assertEqual(results[0]["source_sha256"].strip(), source_hash)
            self.assertEqual(sha256(source.read_bytes()).hexdigest(), source_hash)
            with psycopg.connect(writer_dsn) as conn, conn.cursor() as cur:
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    cur.execute("DELETE FROM vault_note_index WHERE vault_id=%s", (vault_id,))

    def test_dashboard_and_mlflow_roles_are_scoped(self) -> None:
        with psycopg.connect(self.dashboard_dsn) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM dashboard_run_review")
            self.assertIsNotNone(cur.fetchone()[0])
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT COUNT(*) FROM runs")
        with psycopg.connect(self.mlflow_dsn) as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT has_schema_privilege(current_user,'mlflow_tracking','USAGE'), "
                "has_schema_privilege(current_user,'mlflow_tracking','CREATE'), "
                "has_table_privilege(current_user,'public.runs','SELECT')"
            )
            self.assertEqual(cur.fetchone(), (True, True, False))

    def test_roles_enforce_retrieval_read_only_boundary(self) -> None:
        with psycopg.connect(self.reader_dsn) as conn, conn.cursor() as cur:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                cur.execute("SELECT COUNT(*) FROM ledger_events")
        with psycopg.connect(self.reader_dsn) as conn, conn.cursor() as cur:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                cur.execute(
                    "INSERT INTO evidence_passages (passage_id, revision_id, heading, passage, synthetic_embedding) "
                    "VALUES ('not-allowed', 'FIC-NOTE-001-R1', 'x', 'x', '[0,0,0]'::vector)"
                )
        with psycopg.connect(self.writer_dsn) as conn, conn.cursor() as cur:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                cur.execute(
                    "INSERT INTO evidence_passages (passage_id, revision_id, heading, passage, synthetic_embedding) "
                    "VALUES ('not-allowed', 'FIC-NOTE-001-R1', 'x', 'x', '[0,0,0]'::vector)"
                )

    def test_cutoff_permission_revision_and_settlement_filters_apply_before_ranking(self) -> None:
        cutoff = session_cutoff_ist("2026-12-17", "09:00")
        self.assertEqual(cutoff.utcoffset().total_seconds(), 19800)
        hybrid = search_evidence(
            self.reader_dsn,
            "cash reserve risk control",
            cutoff,
            issuer_id="FIC-ISSUER-01",
            trading_horizon="next_session",
            role="paper_analyst",
            vector=[0.95, 0.10, 0.05],
        )
        evidence_ids = {item["evidence_id"] for item in hybrid}
        revisions = {item["revision_id"] for item in hybrid}
        self.assertIn("FIC-NOTE-001", evidence_ids)
        self.assertIn("FIC-CASE-001", evidence_ids)
        self.assertIn("FIC-NOTE-003-R1", revisions)
        self.assertNotIn("FIC-NOTE-002", evidence_ids)
        self.assertNotIn("FIC-NOTE-003-R2", revisions)
        self.assertNotIn("FIC-NOTE-004", evidence_ids)
        self.assertNotIn("FIC-NOTE-005", evidence_ids)
        self.assertNotIn("FIC-CASE-002", evidence_ids)

        manager_results = search_evidence(
            self.reader_dsn,
            "cash reserve risk control",
            cutoff,
            issuer_id="FIC-ISSUER-01",
            trading_horizon="next_session",
            role="portfolio_manager",
        )
        self.assertIn("FIC-NOTE-005", {item["evidence_id"] for item in manager_results})

        vector_only = search_evidence(
            self.reader_dsn,
            "zzzxylophoneqzx",
            cutoff,
            issuer_id="FIC-ISSUER-01",
            trading_horizon="next_session",
            role="paper_analyst",
            vector=[0.95, 0.10, 0.05],
        )
        vector_ids = {item["evidence_id"] for item in vector_only}
        self.assertIn("FIC-NOTE-001", vector_ids)
        self.assertNotIn("FIC-NOTE-002", vector_ids)
        self.assertNotIn("FIC-NOTE-004", vector_ids)
        self.assertNotIn("FIC-NOTE-005", vector_ids)
        self.assertNotIn("FIC-CASE-002", vector_ids)

        exact_id = search_evidence(
            self.reader_dsn,
            "cash reserve risk control",
            cutoff,
            issuer_id="FIC-ISSUER-01",
            trading_horizon="next_session",
            evidence_id="FIC-NOTE-001",
        )
        self.assertEqual({item["evidence_id"] for item in exact_id}, {"FIC-NOTE-001"})

        other_issuer = search_evidence(
            self.reader_dsn,
            "cash reserve risk control",
            cutoff,
            issuer_id="FIC-ISSUER-02",
            trading_horizon="next_session",
        )
        self.assertIn("FIC-NOTE-006", {item["evidence_id"] for item in other_issuer})
        self.assertNotIn("FIC-NOTE-001", {item["evidence_id"] for item in other_issuer})

        other_horizon = search_evidence(
            self.reader_dsn,
            "cash reserve risk control",
            cutoff,
            issuer_id="FIC-ISSUER-01",
            trading_horizon="long_term",
        )
        self.assertIn("FIC-NOTE-007", {item["evidence_id"] for item in other_horizon})
        self.assertNotIn("FIC-NOTE-001", {item["evidence_id"] for item in other_horizon})


if __name__ == "__main__":
    unittest.main()
