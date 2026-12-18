DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='d1_dashboard_role') THEN
        CREATE ROLE d1_dashboard_role NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='d1_mlflow_role') THEN
        CREATE ROLE d1_mlflow_role NOLOGIN;
    END IF;
END
$$;

CREATE SCHEMA IF NOT EXISTS mlflow_tracking AUTHORIZATION d1_mlflow_role;
GRANT USAGE, CREATE ON SCHEMA mlflow_tracking TO d1_mlflow_role;
ALTER ROLE d1_mlflow_login SET search_path TO mlflow_tracking;

CREATE OR REPLACE VIEW dashboard_run_review AS
SELECT run_id, input_hash, status, book, session, instrument, cutoff_ist, mode,
       experiment_version, starting_cash, cash_after_entry, shares_after_entry,
       cash_after_exit, shares_after_exit, entry_cost_total, exit_proceeds_net,
       gross_pnl, total_charges, net_pnl, break_even_exit, reconciled,
       paper_only, snapshot_hash, created_at
FROM runs
WHERE paper_only = TRUE;

CREATE OR REPLACE VIEW dashboard_vault_provenance AS
SELECT vault_id, note_id, source_path, revision_id, source_sha256, title, indexed_at
FROM vault_note_index
WHERE is_present = TRUE;

GRANT USAGE ON SCHEMA public TO d1_dashboard_role;
GRANT SELECT ON dashboard_run_review, dashboard_vault_provenance TO d1_dashboard_role;
REVOKE ALL ON runs, ledger_events, run_checkpoints, vault_note_index
    FROM d1_dashboard_role, d1_mlflow_role;
REVOKE ALL ON SCHEMA public FROM d1_mlflow_role;
GRANT d1_dashboard_role TO d1_dashboard_login;
GRANT d1_mlflow_role TO d1_mlflow_login;
