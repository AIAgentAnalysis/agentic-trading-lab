"""Durable ledger storage: PostgreSQL operational backend + isolated SQLite test backend."""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import sqlite3
from typing import Protocol

from .models import LedgerEvent, RunResult
from .simulator import IdempotencyConflictError

POSTGRES_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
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

CREATE TABLE IF NOT EXISTS ledger_events (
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

CREATE TABLE IF NOT EXISTS run_checkpoints (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    stage TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, stage)
);

CREATE TABLE IF NOT EXISTS model_pointers (
    book TEXT PRIMARY KEY,
    active_version TEXT NOT NULL,
    recovery_version TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

SQLITE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    input_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    book TEXT NOT NULL,
    session TEXT NOT NULL,
    instrument TEXT NOT NULL,
    cutoff_ist TEXT NOT NULL,
    mode TEXT NOT NULL,
    experiment_version TEXT NOT NULL,
    starting_cash TEXT NOT NULL,
    cash_after_entry TEXT NOT NULL,
    shares_after_entry INTEGER NOT NULL,
    cash_after_exit TEXT NOT NULL,
    shares_after_exit INTEGER NOT NULL,
    entry_cost_total TEXT NOT NULL,
    exit_proceeds_net TEXT NOT NULL,
    gross_pnl TEXT NOT NULL,
    total_charges TEXT NOT NULL,
    net_pnl TEXT NOT NULL,
    break_even_exit TEXT NOT NULL,
    reconciled INTEGER NOT NULL,
    paper_only INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ledger_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    book TEXT NOT NULL,
    session TEXT NOT NULL,
    instrument TEXT NOT NULL,
    decision TEXT NOT NULL,
    fill_sequence INTEGER NOT NULL,
    side TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    price TEXT NOT NULL,
    charges TEXT NOT NULL,
    cash_delta TEXT NOT NULL,
    cash_after TEXT NOT NULL,
    shares_after INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (book, session, instrument, decision, fill_sequence)
);

CREATE TABLE IF NOT EXISTS run_checkpoints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(run_id),
    stage TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (run_id, stage)
);

CREATE TABLE IF NOT EXISTS model_pointers (
    book TEXT PRIMARY KEY,
    active_version TEXT NOT NULL,
    recovery_version TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

CHECKPOINT_STAGES = ("VALIDATED", "SIMULATED", "RECONCILED", "SETTLED")


class LedgerStore(Protocol):
    backend_name: str

    def initialize(self) -> None: ...
    def get_run(self, run_id: str) -> RunResult | None: ...
    def save_run(self, result: RunResult) -> RunResult: ...
    def list_checkpoints(self, run_id: str) -> list[str]: ...
    def count_events(self, run_id: str | None = None) -> int: ...


def _row_to_result(row: tuple, event_rows: list[tuple], *, replay: bool) -> RunResult:
    events = tuple(
        LedgerEvent(
            run_id=str(ev[0]),
            book=str(ev[1]),
            session=str(ev[2]),
            instrument=str(ev[3]),
            decision=str(ev[4]),
            fill_sequence=int(ev[5]),
            side=str(ev[6]),
            quantity=int(ev[7]),
            price=Decimal(str(ev[8])),
            charges=Decimal(str(ev[9])),
            cash_delta=Decimal(str(ev[10])),
            cash_after=Decimal(str(ev[11])),
            shares_after=int(ev[12]),
        )
        for ev in event_rows
    )
    return RunResult(
        run_id=str(row[0]),
        input_hash=str(row[1]),
        status=str(row[2]),
        book=str(row[3]),
        session=str(row[4]),
        instrument=str(row[5]),
        cutoff_ist=str(row[6]),
        mode=str(row[7]),
        experiment_version=str(row[8]),
        starting_cash=Decimal(str(row[9])),
        cash_after_entry=Decimal(str(row[10])),
        shares_after_entry=int(row[11]),
        cash_after_exit=Decimal(str(row[12])),
        shares_after_exit=int(row[13]),
        entry_cost_total=Decimal(str(row[14])),
        exit_proceeds_net=Decimal(str(row[15])),
        gross_pnl=Decimal(str(row[16])),
        total_charges=Decimal(str(row[17])),
        net_pnl=Decimal(str(row[18])),
        break_even_exit=Decimal(str(row[19])),
        reconciled=bool(row[20]),
        events=events,
        idempotent_replay=replay,
        paper_only=bool(row[21]),
        live_orders_enabled=False,
    )


class SQLiteTestLedgerStore:
    """Isolated SQLite store for unit tests and local Milestone 1 exercises ONLY.

    Per docs/market-data-and-paper-trading.md, PostgreSQL is the sole operational
    ledger once deployed; never run SQLite in parallel as a second ledger.
    """

    backend_name = "sqlite-test-only"

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path, isolation_level=None)
        self._conn.execute("PRAGMA foreign_keys = ON")

    def initialize(self) -> None:
        self._conn.executescript(SQLITE_SCHEMA_SQL)

    def close(self) -> None:
        self._conn.close()

    def _fetch_run(self, run_id: str, *, replay: bool) -> RunResult | None:
        row = self._conn.execute(
            """
            SELECT run_id, input_hash, status, book, session, instrument, cutoff_ist,
                   mode, experiment_version, starting_cash, cash_after_entry,
                   shares_after_entry, cash_after_exit, shares_after_exit,
                   entry_cost_total, exit_proceeds_net, gross_pnl, total_charges,
                   net_pnl, break_even_exit, reconciled, paper_only
            FROM runs WHERE run_id = ?
            """,
            (run_id,),
        ).fetchone()
        if row is None:
            return None
        ev_rows = self._conn.execute(
            """
            SELECT run_id, book, session, instrument, decision, fill_sequence, side,
                   quantity, price, charges, cash_delta, cash_after, shares_after
            FROM ledger_events WHERE run_id = ? ORDER BY fill_sequence ASC
            """,
            (run_id,),
        ).fetchall()
        return _row_to_result(row, ev_rows, replay=replay)

    def get_run(self, run_id: str) -> RunResult | None:
        return self._fetch_run(run_id, replay=False)

    def save_run(self, result: RunResult) -> RunResult:
        self._conn.execute("BEGIN IMMEDIATE")
        try:
            existing = self._fetch_run(result.run_id, replay=True)
            if existing is not None:
                if existing.input_hash != result.input_hash:
                    raise IdempotencyConflictError(
                        f"run_id {result.run_id!r} already exists with different inputs."
                    )
                self._conn.execute("COMMIT")
                return existing

            self._conn.execute(
                """
                INSERT INTO runs (
                    run_id, input_hash, status, book, session, instrument, cutoff_ist,
                    mode, experiment_version, starting_cash, cash_after_entry,
                    shares_after_entry, cash_after_exit, shares_after_exit,
                    entry_cost_total, exit_proceeds_net, gross_pnl, total_charges,
                    net_pnl, break_even_exit, reconciled, paper_only
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.input_hash,
                    result.status,
                    result.book,
                    result.session,
                    result.instrument,
                    result.cutoff_ist,
                    result.mode,
                    result.experiment_version,
                    str(result.starting_cash),
                    str(result.cash_after_entry),
                    result.shares_after_entry,
                    str(result.cash_after_exit),
                    result.shares_after_exit,
                    str(result.entry_cost_total),
                    str(result.exit_proceeds_net),
                    str(result.gross_pnl),
                    str(result.total_charges),
                    str(result.net_pnl),
                    str(result.break_even_exit),
                    int(result.reconciled),
                    int(result.paper_only),
                ),
            )
            for ev in result.events:
                self._conn.execute(
                    """
                    INSERT INTO ledger_events (
                        run_id, book, session, instrument, decision, fill_sequence, side,
                        quantity, price, charges, cash_delta, cash_after, shares_after
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ev.run_id,
                        ev.book,
                        ev.session,
                        ev.instrument,
                        ev.decision,
                        ev.fill_sequence,
                        ev.side,
                        ev.quantity,
                        str(ev.price),
                        str(ev.charges),
                        str(ev.cash_delta),
                        str(ev.cash_after),
                        ev.shares_after,
                    ),
                )
            for stage in CHECKPOINT_STAGES:
                self._conn.execute(
                    "INSERT INTO run_checkpoints (run_id, stage) VALUES (?, ?)",
                    (result.run_id, stage),
                )
            self._conn.execute("COMMIT")
            return replace(result, idempotent_replay=False)
        except sqlite3.IntegrityError as exc:
            self._conn.execute("ROLLBACK")
            raise IdempotencyConflictError(
                f"Duplicate economic event key or run constraint violation: {exc}"
            ) from exc
        except Exception:
            self._conn.execute("ROLLBACK")
            raise

    def list_checkpoints(self, run_id: str) -> list[str]:
        rows = self._conn.execute(
            "SELECT stage FROM run_checkpoints WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
        return [str(r[0]) for r in rows]

    def count_events(self, run_id: str | None = None) -> int:
        if run_id is None:
            row = self._conn.execute("SELECT COUNT(*) FROM ledger_events").fetchone()
        else:
            row = self._conn.execute(
                "SELECT COUNT(*) FROM ledger_events WHERE run_id = ?", (run_id,)
            ).fetchone()
        return int(row[0])


class PostgresLedgerStore:
    """Authoritative PostgreSQL ledger store (requires psycopg[binary])."""

    backend_name = "postgresql"

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def _connect(self):
        try:
            import psycopg  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "psycopg is not installed. Install optional extra: pip install -e '.[db]'"
            ) from exc
        return psycopg.connect(self._dsn)

    def initialize(self) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(POSTGRES_SCHEMA_SQL)
            conn.commit()

    def _fetch_run(self, cur, run_id: str, *, replay: bool) -> RunResult | None:
        cur.execute(
            """
            SELECT run_id, input_hash, status, book, session, instrument, cutoff_ist,
                   mode, experiment_version, starting_cash, cash_after_entry,
                   shares_after_entry, cash_after_exit, shares_after_exit,
                   entry_cost_total, exit_proceeds_net, gross_pnl, total_charges,
                   net_pnl, break_even_exit, reconciled, paper_only
            FROM runs WHERE run_id = %s
            """,
            (run_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        cur.execute(
            """
            SELECT run_id, book, session, instrument, decision, fill_sequence, side,
                   quantity, price, charges, cash_delta, cash_after, shares_after
            FROM ledger_events WHERE run_id = %s ORDER BY fill_sequence ASC
            """,
            (run_id,),
        )
        return _row_to_result(row, cur.fetchall(), replay=replay)

    def get_run(self, run_id: str) -> RunResult | None:
        with self._connect() as conn, conn.cursor() as cur:
            return self._fetch_run(cur, run_id, replay=False)

    def save_run(self, result: RunResult) -> RunResult:
        import psycopg  # type: ignore[import-not-found]

        with self._connect() as conn:
            try:
                with conn.cursor() as cur:
                    existing = self._fetch_run(cur, result.run_id, replay=True)
                    if existing is not None:
                        if existing.input_hash != result.input_hash:
                            raise IdempotencyConflictError(
                                f"run_id {result.run_id!r} already exists with different inputs."
                            )
                        return existing

                    cur.execute(
                        """
                        INSERT INTO runs (
                            run_id, input_hash, status, book, session, instrument, cutoff_ist,
                            mode, experiment_version, starting_cash, cash_after_entry,
                            shares_after_entry, cash_after_exit, shares_after_exit,
                            entry_cost_total, exit_proceeds_net, gross_pnl, total_charges,
                            net_pnl, break_even_exit, reconciled, paper_only
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        """,
                        (
                            result.run_id,
                            result.input_hash,
                            result.status,
                            result.book,
                            result.session,
                            result.instrument,
                            result.cutoff_ist,
                            result.mode,
                            result.experiment_version,
                            result.starting_cash,
                            result.cash_after_entry,
                            result.shares_after_entry,
                            result.cash_after_exit,
                            result.shares_after_exit,
                            result.entry_cost_total,
                            result.exit_proceeds_net,
                            result.gross_pnl,
                            result.total_charges,
                            result.net_pnl,
                            result.break_even_exit,
                            result.reconciled,
                            result.paper_only,
                        ),
                    )
                    for ev in result.events:
                        cur.execute(
                            """
                            INSERT INTO ledger_events (
                                run_id, book, session, instrument, decision, fill_sequence, side,
                                quantity, price, charges, cash_delta, cash_after, shares_after
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                ev.run_id,
                                ev.book,
                                ev.session,
                                ev.instrument,
                                ev.decision,
                                ev.fill_sequence,
                                ev.side,
                                ev.quantity,
                                ev.price,
                                ev.charges,
                                ev.cash_delta,
                                ev.cash_after,
                                ev.shares_after,
                            ),
                        )
                    for stage in CHECKPOINT_STAGES:
                        cur.execute(
                            "INSERT INTO run_checkpoints (run_id, stage) VALUES (%s, %s)",
                            (result.run_id, stage),
                        )
                conn.commit()
                return replace(result, idempotent_replay=False)
            except psycopg.errors.UniqueViolation as exc:
                conn.rollback()
                raise IdempotencyConflictError(
                    f"Duplicate economic event key or run constraint violation: {exc}"
                ) from exc
            except Exception:
                conn.rollback()
                raise

    def list_checkpoints(self, run_id: str) -> list[str]:
        with self._connect() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT stage FROM run_checkpoints WHERE run_id = %s ORDER BY id ASC",
                (run_id,),
            )
            return [str(r[0]) for r in cur.fetchall()]

    def count_events(self, run_id: str | None = None) -> int:
        with self._connect() as conn, conn.cursor() as cur:
            if run_id is None:
                cur.execute("SELECT COUNT(*) FROM ledger_events")
            else:
                cur.execute("SELECT COUNT(*) FROM ledger_events WHERE run_id = %s", (run_id,))
            return int(cur.fetchone()[0])
