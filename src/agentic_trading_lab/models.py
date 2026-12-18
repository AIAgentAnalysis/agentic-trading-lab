"""Data models for deterministic Milestone 1 paper-trade runs."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
import hashlib
import json


def _decimal_str(value: Decimal) -> str:
    return format(value.normalize(), "f")


@dataclass(frozen=True)
class PaperTradeInput:
    """Fully funded long equity round-trip parameters in INR."""

    book: str
    session: str
    instrument: str
    starting_cash: Decimal
    quantity: int
    buy_fill: Decimal
    sell_fill: Decimal
    entry_charges: Decimal
    exit_charges: Decimal
    cutoff_ist: str = "09:00"
    mode: str = "exercise"
    experiment_version: str = "milestone-1-fixture"

    def canonical_dict(self) -> dict[str, object]:
        return {
            "book": self.book,
            "session": self.session,
            "instrument": self.instrument,
            "starting_cash": _decimal_str(self.starting_cash),
            "quantity": self.quantity,
            "buy_fill": _decimal_str(self.buy_fill),
            "sell_fill": _decimal_str(self.sell_fill),
            "entry_charges": _decimal_str(self.entry_charges),
            "exit_charges": _decimal_str(self.exit_charges),
            "cutoff_ist": self.cutoff_ist,
            "mode": self.mode,
            "experiment_version": self.experiment_version,
        }


@dataclass(frozen=True)
class RunRequest:
    """Idempotent request envelope shared across scheduler, API, and ledger."""

    run_id: str
    trade: PaperTradeInput
    snapshot_hash: str | None = None

    def input_hash(self) -> str:
        payload = {
            "run_id": self.run_id,
            "snapshot_hash": self.snapshot_hash or "",
            "trade": self.trade.canonical_dict(),
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class LedgerEvent:
    """Single immutable accounting event keyed to prevent duplicate fills."""

    run_id: str
    book: str
    session: str
    instrument: str
    decision: str
    fill_sequence: int
    side: str
    quantity: int
    price: Decimal
    charges: Decimal
    cash_delta: Decimal
    cash_after: Decimal
    shares_after: int

    def economic_key(self) -> tuple[str, str, str, str, int]:
        return (self.book, self.session, self.instrument, self.decision, self.fill_sequence)

    def to_dict(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "event_key": list(self.economic_key()),
            "book": self.book,
            "session": self.session,
            "instrument": self.instrument,
            "decision": self.decision,
            "fill_sequence": self.fill_sequence,
            "side": self.side,
            "quantity": self.quantity,
            "price": str(self.price),
            "charges": str(self.charges),
            "cash_delta": str(self.cash_delta),
            "cash_after": str(self.cash_after),
            "shares_after": self.shares_after,
        }


@dataclass(frozen=True)
class RunResult:
    """Reconciled outcome of a single paper-trading run."""

    run_id: str
    input_hash: str
    status: str
    book: str
    session: str
    instrument: str
    cutoff_ist: str
    mode: str
    experiment_version: str
    starting_cash: Decimal
    cash_after_entry: Decimal
    shares_after_entry: int
    cash_after_exit: Decimal
    shares_after_exit: int
    entry_cost_total: Decimal
    exit_proceeds_net: Decimal
    gross_pnl: Decimal
    total_charges: Decimal
    net_pnl: Decimal
    break_even_exit: Decimal
    reconciled: bool
    events: tuple[LedgerEvent, ...]
    idempotent_replay: bool = False
    paper_only: bool = True
    live_orders_enabled: bool = False
    snapshot_hash: str | None = None

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        for key in (
            "starting_cash",
            "cash_after_entry",
            "cash_after_exit",
            "entry_cost_total",
            "exit_proceeds_net",
            "gross_pnl",
            "total_charges",
            "net_pnl",
            "break_even_exit",
        ):
            data[key] = str(getattr(self, key))
        data["events"] = [event.to_dict() for event in self.events]
        return data
