"""Read-only local paper-run review UI."""

from __future__ import annotations
import pandas as pd
import psycopg
import streamlit as st
from agentic_trading_lab.db_config import connection_dsn

st.set_page_config(page_title="Paper run review", layout="wide")
st.title("Paper run review")
st.caption(
    "Read-only settled paper-run data. Indexed note metadata is listed separately "
    "and is not linked to individual runs."
)

dsn = connection_dsn("DASHBOARD_DB")
with psycopg.connect(dsn) as conn:
    runs = pd.read_sql_query(
        """
        SELECT run_id, status, book, session, instrument, starting_cash,
               cash_after_entry, shares_after_entry, cash_after_exit, shares_after_exit,
               entry_cost_total, total_charges, gross_pnl, net_pnl, reconciled,
               snapshot_hash, created_at
        FROM dashboard_run_review
        ORDER BY created_at DESC
        LIMIT 200
        """,
        conn,
    )
    provenance = pd.read_sql_query(
        """
        SELECT vault_id, source_path, title, revision_id, source_sha256, indexed_at
        FROM dashboard_vault_provenance
        ORDER BY indexed_at DESC, source_path
        LIMIT 200
        """,
        conn,
    )

st.subheader("Paper runs")
if runs.empty:
    st.info("No paper runs have been recorded yet.")
else:
    st.dataframe(runs, hide_index=True, use_container_width=True)

st.subheader("Indexed note metadata (not linked to individual runs)")
if provenance.empty:
    st.info("No project-vault notes have been indexed yet.")
else:
    st.dataframe(provenance, hide_index=True, use_container_width=True)
