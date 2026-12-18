from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from agentic_trading_lab.api import create_app
from agentic_trading_lab.service import PaperLedgerService
from agentic_trading_lab.storage import SQLiteTestLedgerStore


class WorkerApiSecurityTests(unittest.TestCase):
    def setUp(self):
        store = SQLiteTestLedgerStore(":memory:")
        store.initialize()
        self.client = TestClient(create_app(PaperLedgerService(store), api_token="test-only-token"))

    def test_run_and_status_require_bearer_token_and_retry_is_idempotent(self):
        payload = {
            "run_id": "api-test-run",
            "snapshot_hash": "sha256:fictional-snapshot",
            "trade": {
                "book": "api-test-book",
                "session": "2026-12-17",
                "instrument": "FIC-API",
                "starting_cash": "100000",
                "quantity": 10,
                "buy_fill": "500",
                "sell_fill": "502",
                "entry_charges": "12",
                "exit_charges": "12",
                "cutoff_ist": "09:00",
                "mode": "exercise",
                "experiment_version": "test",
            },
        }
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.post("/runs", json=payload).status_code, 401)
        headers = {"Authorization": "Bearer test-only-token"}
        first = self.client.post("/runs", json=payload, headers=headers)
        second = self.client.post("/runs", json=payload, headers=headers)
        status = self.client.get("/runs/api-test-run", headers=headers)
        self.assertEqual(first.status_code, 201, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        self.assertTrue(second.json()["idempotent_replay"])
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["snapshot_hash"], "sha256:fictional-snapshot")
        self.assertEqual(len(status.json()["events"]), 2)
        self.assertEqual(self.client.get("/runs/api-test-run").status_code, 401)


if __name__ == "__main__":
    unittest.main()
