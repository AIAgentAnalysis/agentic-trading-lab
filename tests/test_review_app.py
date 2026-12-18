from __future__ import annotations

import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd


class ReviewAppSmokeTests(unittest.TestCase):
    def test_script_imports_and_displays_curated_runs_and_unlinked_notes(self) -> None:
        runs = pd.DataFrame(
            [
                {
                    "run_id": "review-smoke-01",
                    "snapshot_hash": "fictional-review-01",
                    "cash_after_entry": "94988.00",
                    "cash_after_exit": "99996.00",
                    "total_charges": "24.00",
                    "net_pnl": "-4.00",
                }
            ]
        )
        notes = pd.DataFrame(
            [
                {
                    "vault_id": "review-smoke-vault",
                    "source_path": "example.md",
                    "title": "Fictional note",
                    "revision_id": "fictional-note-r1",
                    "source_sha256": "0" * 64,
                    "indexed_at": "2026-12-18T00:00:00Z",
                }
            ]
        )
        displayed_tables: list[pd.DataFrame] = []
        section_titles: list[str] = []

        def display_table(table: pd.DataFrame, **_: object) -> None:
            displayed_tables.append(table)

        app_path = (
            Path(__file__).resolve().parents[1]
            / "src"
            / "agentic_trading_lab"
            / "review_app.py"
        )

        with (
            patch.dict(
                os.environ,
                {
                    "DASHBOARD_DB_URL": "postgresql://review-test/db",
                    "DASHBOARD_DB_PASSWORD_FILE": "",
                    "DASHBOARD_DB_PASSWORD": "",
                },
            ),
            patch("psycopg.connect", return_value=MagicMock()) as connect,
            patch("pandas.read_sql_query", side_effect=[runs, notes]) as read_query,
            patch("streamlit.set_page_config"),
            patch("streamlit.title"),
            patch("streamlit.caption") as caption,
            patch("streamlit.subheader", side_effect=section_titles.append),
            patch("streamlit.info"),
            patch("streamlit.dataframe", side_effect=display_table),
        ):
            runpy.run_path(str(app_path))

        connect.assert_called_once_with("postgresql://review-test/db")
        self.assertEqual(len(read_query.call_args_list), 2)
        self.assertIn("FROM dashboard_run_review", read_query.call_args_list[0].args[0])
        self.assertIn("FROM dashboard_vault_provenance", read_query.call_args_list[1].args[0])
        self.assertEqual(len(displayed_tables), 2)
        self.assertIs(displayed_tables[0], runs)
        self.assertIs(displayed_tables[1], notes)
        self.assertEqual(
            section_titles,
            ["Paper runs", "Indexed note metadata (not linked to individual runs)"],
        )
        self.assertIn("not linked to individual runs", caption.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
