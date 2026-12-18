CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    input_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    book TEXT NOT NULL,
    session TEXT NOT NULL,
    instrument TEXT NOT NULL,
    cutoff_ist TEXT NOT NULL,
    mode TEXT NOT NULL,
    experiment_version TEXT NOT NULL,
    starting_cash NUMERIC(18, 2) NOT NULL,
    cash_after_entry NUMERIC(18, 2) NOT NULL,
    shares_after_entry INTEGER NOT NULL,
    cash_after_exit NUMERIC(18, 2) NOT NULL,
    shares_after_exit INTEGER NOT NULL,
    entry_cost_total NUMERIC(18, 2) NOT NULL,
    exit_proceeds_net NUMERIC(18, 2) NOT NULL,
    gross_pnl NUMERIC(18, 2) NOT NULL,
    total_charges NUMERIC(18, 2) NOT NULL,
    net_pnl NUMERIC(18, 2) NOT NULL,
    break_even_exit NUMERIC(18, 2) NOT NULL,
    reconciled BOOLEAN NOT NULL,
    paper_only BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ledger_events (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    book TEXT NOT NULL,
    session TEXT NOT NULL,
    instrument TEXT NOT NULL,
    decision TEXT NOT NULL,
    fill_sequence INTEGER NOT NULL,
    side TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    price NUMERIC(18, 2) NOT NULL,
    charges NUMERIC(18, 2) NOT NULL,
    cash_delta NUMERIC(18, 2) NOT NULL,
    cash_after NUMERIC(18, 2) NOT NULL,
    shares_after INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (book, session, instrument, decision, fill_sequence)
);

CREATE TABLE run_checkpoints (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    stage TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, stage)
);

CREATE TABLE model_pointers (
    book TEXT PRIMARY KEY,
    active_version TEXT NOT NULL,
    recovery_version TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
