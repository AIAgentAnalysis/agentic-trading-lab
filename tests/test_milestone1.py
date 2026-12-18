"""Milestone 1 verification tests (stdlib unittest + pytest compatible)."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agentic_trading_lab.macro import inspect_macro_csv
from agentic_trading_lab.models import PaperTradeInput, RunRequest
from agentic_trading_lab.service import PaperLedgerService
from agentic_trading_lab.simulator import (
    IdempotencyConflictError,
    InsufficientCashError,
    ValidationError,
    parse_example_markdown,
)
from agentic_trading_lab.storage import SQLiteTestLedgerStore


class Milestone1PaperLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = SQLiteTestLedgerStore(":memory:")
        self.store.initialize()
        self.service = PaperLedgerService(self.store)
        self.example_trade = parse_example_markdown(ROOT / "vault" / "Example.md")

    def tearDown(self) -> None:
        self.store.close()

    def test_example_markdown_fixture_math(self) -> None:
        result = self.service.execute_run(RunRequest(run_id="run-001", trade=self.example_trade))
        self.assertEqual(result.starting_cash, Decimal("100000.00"))
        self.assertEqual(result.entry_cost_total, Decimal("5012.00"))
        self.assertEqual(result.cash_after_entry, Decimal("94988.00"))
        self.assertEqual(result.shares_after_entry, 10)
        self.assertEqual(result.exit_proceeds_net, Decimal("5008.00"))
        self.assertEqual(result.cash_after_exit, Decimal("99996.00"))
        self.assertEqual(result.shares_after_exit, 0)
        self.assertEqual(result.gross_pnl, Decimal("20.00"))
        self.assertEqual(result.total_charges, Decimal("24.00"))
        self.assertEqual(result.net_pnl, Decimal("-4.00"))
        self.assertEqual(result.break_even_exit, Decimal("502.40"))
        self.assertTrue(result.reconciled)
        self.assertTrue(result.paper_only)
        self.assertFalse(result.live_orders_enabled)
        self.assertFalse(result.idempotent_replay)
        self.assertEqual(
            self.service.list_checkpoints("run-001"),
            ["VALIDATED", "SIMULATED", "RECONCILED", "SETTLED"],
        )

    def test_retry_same_run_id_is_idempotent(self) -> None:
        req = RunRequest(
            run_id="run-idem", trade=self.example_trade, snapshot_hash="sha256:fixture"
        )
        first = self.service.execute_run(req)
        second = self.service.execute_run(req)
        self.assertFalse(first.idempotent_replay)
        self.assertTrue(second.idempotent_replay)
        self.assertEqual(first.cash_after_exit, second.cash_after_exit)
        self.assertEqual(first.snapshot_hash, "sha256:fixture")
        self.assertEqual(second.snapshot_hash, "sha256:fixture")
        self.assertEqual(self.service.get_run("run-idem").snapshot_hash, "sha256:fixture")
        self.assertEqual(self.service.count_events("run-idem"), 2)

    def test_same_run_id_changed_inputs_rejected(self) -> None:
        req1 = RunRequest(run_id="run-conflict", trade=self.example_trade)
        self.service.execute_run(req1)
        changed = replace(self.example_trade, sell_fill=Decimal("505"))
        with self.assertRaises(IdempotencyConflictError):
            self.service.execute_run(RunRequest(run_id="run-conflict", trade=changed))
        self.assertEqual(self.service.count_events("run-conflict"), 2)

    def test_different_run_id_same_economic_event_key_rejected(self) -> None:
        self.service.execute_run(RunRequest(run_id="run-a", trade=self.example_trade))
        with self.assertRaises(IdempotencyConflictError):
            self.service.execute_run(RunRequest(run_id="run-b", trade=self.example_trade))
        self.assertEqual(self.service.count_events(), 2)
        self.assertIsNone(self.service.get_run("run-b"))

    def test_insufficient_cash_and_invalid_inputs_rejected(self) -> None:
        broke = replace(self.example_trade, starting_cash=Decimal("5011.99"))
        with self.assertRaises(InsufficientCashError):
            self.service.execute_run(RunRequest(run_id="run-broke", trade=broke))
        bad_qty = PaperTradeInput(
            book="paper-exercise",
            session="2026-12-17",
            instrument="EXAMPLE_EQ",
            starting_cash=Decimal("100000"),
            quantity=0,
            buy_fill=Decimal("500"),
            sell_fill=Decimal("502"),
            entry_charges=Decimal("12"),
            exit_charges=Decimal("12"),
        )
        with self.assertRaises(ValidationError):
            self.service.execute_run(RunRequest(run_id="run-bad-qty", trade=bad_qty))
        self.assertEqual(self.service.count_events(), 0)

    def test_macro_snapshot_import_validation(self) -> None:
        macro_path = ROOT / "data" / "macro" / "2016-2025" / "macro.csv"
        if not macro_path.exists():
            self.skipTest("Local macro snapshot not present.")
        summary = inspect_macro_csv(macro_path)
        self.assertEqual(summary.total_rows, 2609)
        self.assertEqual(summary.duplicate_dates, 0)
        self.assertEqual(summary.non_monotonic_dates, 0)
        self.assertEqual(summary.both_numeric, 2489)
        self.assertEqual(summary.missing_one_or_both, 120)
        self.assertEqual(summary.fx_only, 8)
        self.assertEqual(summary.yield_only, 10)
        self.assertEqual(summary.neither, 102)
        self.assertEqual(summary.first_both_date, "2016-01-04")
        self.assertEqual(summary.last_both_date, "2025-12-31")
        self.assertFalse(summary.forecast_ready)


if __name__ == "__main__":
    unittest.main()
