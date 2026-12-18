"""Deterministic, paper-only INR round-trip simulator and fixture parser."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import re

from .models import LedgerEvent, PaperTradeInput, RunRequest, RunResult

PAISE = Decimal("0.01")


class ValidationError(ValueError):
    """Raised when trade or run inputs fail deterministic checks."""


class InsufficientCashError(ValidationError):
    """Raised when settled cash cannot cover the entry outlay plus charges."""


class IdempotencyConflictError(RuntimeError):
    """Raised when a run_id or economic event key collides with different data."""


class ReconciliationError(RuntimeError):
    """Raised if simulated cash flows fail independent reconciliation."""


def _q2(value: Decimal) -> Decimal:
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def validate_run_request(request: RunRequest) -> None:
    if not request.run_id or not request.run_id.strip():
        raise ValidationError("run_id must be non-empty.")
    trade = request.trade
    for field_name in ("book", "session", "instrument", "cutoff_ist", "mode", "experiment_version"):
        value = getattr(trade, field_name)
        if not value or not str(value).strip():
            raise ValidationError(f"{field_name} must be non-empty.")
    if trade.quantity <= 0 or isinstance(trade.quantity, bool):
        raise ValidationError("quantity must be a positive whole number of shares.")
    if trade.starting_cash < Decimal("0"):
        raise ValidationError("starting_cash cannot be negative.")
    if trade.buy_fill <= Decimal("0") or trade.sell_fill <= Decimal("0"):
        raise ValidationError("buy_fill and sell_fill must be positive INR prices.")
    if trade.entry_charges < Decimal("0") or trade.exit_charges < Decimal("0"):
        raise ValidationError("entry_charges and exit_charges cannot be negative.")


def simulate_round_trip(request: RunRequest) -> RunResult:
    """Compute cash, shares, P&L, break-even price, and ledger events.

    Strictly paper-only and deterministic: no network calls, no LLMs, no broker orders.
    """
    validate_run_request(request)
    trade = request.trade

    starting_cash = _q2(trade.starting_cash)
    buy_fill = _q2(trade.buy_fill)
    sell_fill = _q2(trade.sell_fill)
    entry_charges = _q2(trade.entry_charges)
    exit_charges = _q2(trade.exit_charges)
    qty = trade.quantity

    buy_notional = _q2(buy_fill * qty)
    entry_cost_total = _q2(buy_notional + entry_charges)
    if entry_cost_total > starting_cash:
        raise InsufficientCashError(
            f"Starting cash INR {starting_cash} is below entry outlay INR {entry_cost_total}."
        )

    cash_after_entry = _q2(starting_cash - entry_cost_total)
    shares_after_entry = qty

    sell_notional = _q2(sell_fill * qty)
    exit_proceeds_net = _q2(sell_notional - exit_charges)
    cash_after_exit = _q2(cash_after_entry + exit_proceeds_net)
    shares_after_exit = 0

    gross_pnl = _q2(sell_notional - buy_notional)
    total_charges = _q2(entry_charges + exit_charges)
    net_pnl = _q2(gross_pnl - total_charges)
    break_even_exit = _q2(buy_fill + (total_charges / Decimal(qty)))

    cash_change = _q2(cash_after_exit - starting_cash)
    if cash_change != net_pnl or shares_after_exit != 0:
        raise ReconciliationError(
            f"Reconciliation failed: cash_change={cash_change}, net_pnl={net_pnl}, "
            f"shares_after_exit={shares_after_exit}"
        )

    events = (
        LedgerEvent(
            run_id=request.run_id,
            book=trade.book,
            session=trade.session,
            instrument=trade.instrument,
            decision="ROUND_TRIP_EXAMPLE",
            fill_sequence=1,
            side="BUY",
            quantity=qty,
            price=buy_fill,
            charges=entry_charges,
            cash_delta=_q2(-entry_cost_total),
            cash_after=cash_after_entry,
            shares_after=shares_after_entry,
        ),
        LedgerEvent(
            run_id=request.run_id,
            book=trade.book,
            session=trade.session,
            instrument=trade.instrument,
            decision="ROUND_TRIP_EXAMPLE",
            fill_sequence=2,
            side="SELL",
            quantity=qty,
            price=sell_fill,
            charges=exit_charges,
            cash_delta=exit_proceeds_net,
            cash_after=cash_after_exit,
            shares_after=shares_after_exit,
        ),
    )

    return RunResult(
        run_id=request.run_id,
        input_hash=request.input_hash(),
        status="SETTLED",
        book=trade.book,
        session=trade.session,
        instrument=trade.instrument,
        cutoff_ist=trade.cutoff_ist,
        mode=trade.mode,
        experiment_version=trade.experiment_version,
        starting_cash=starting_cash,
        cash_after_entry=cash_after_entry,
        shares_after_entry=shares_after_entry,
        cash_after_exit=cash_after_exit,
        shares_after_exit=shares_after_exit,
        entry_cost_total=entry_cost_total,
        exit_proceeds_net=exit_proceeds_net,
        gross_pnl=gross_pnl,
        total_charges=total_charges,
        net_pnl=net_pnl,
        break_even_exit=break_even_exit,
        reconciled=True,
        events=events,
        idempotent_replay=False,
        paper_only=True,
        live_orders_enabled=False,
        snapshot_hash=request.snapshot_hash,
    )


def _extract_number(value_cell: str) -> Decimal:
    cleaned = value_cell.replace(",", "")
    match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
    if not match:
        raise ValidationError(f"Could not parse numeric value from {value_cell!r}")
    return Decimal(match.group(0))


def parse_example_markdown(path: Path) -> PaperTradeInput:
    """Parse inputs directly from the Markdown table in vault/Example.md."""
    text = path.read_text(encoding="utf-8")
    values: dict[str, Decimal] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        parts = [cell.strip() for cell in line.strip("|").split("|")]
        if len(parts) != 2 or parts[0] in ("Input", "---"):
            continue
        values[parts[0].lower()] = _extract_number(parts[1])

    required = {
        "starting cash": "starting_cash",
        "quantity": "quantity",
        "buy fill": "buy_fill",
        "sell fill": "sell_fill",
        "total entry charges": "entry_charges",
        "total exit charges": "exit_charges",
    }
    missing = [key for key in required if key not in values]
    if missing:
        raise ValidationError(f"Missing rows in {path}: {', '.join(missing)}")

    qty_decimal = values["quantity"]
    if qty_decimal != qty_decimal.to_integral_value():
        raise ValidationError("Quantity in Example.md must be a whole number.")

    return PaperTradeInput(
        book="paper-exercise",
        session="2026-12-17",
        instrument="EXAMPLE_EQ",
        starting_cash=values["starting cash"],
        quantity=int(qty_decimal),
        buy_fill=values["buy fill"],
        sell_fill=values["sell fill"],
        entry_charges=values["total entry charges"],
        exit_charges=values["total exit charges"],
        cutoff_ist="09:00",
        mode="exercise",
        experiment_version="milestone-1-fixture",
    )


def load_example_fixture(example_path: Path | None = None) -> PaperTradeInput:
    """Load vault/Example.md when available, otherwise use its exact known values."""
    candidate = example_path or Path("vault/Example.md")
    if candidate.exists():
        return parse_example_markdown(candidate)
    return PaperTradeInput(
        book="paper-exercise",
        session="2026-12-17",
        instrument="EXAMPLE_EQ",
        starting_cash=Decimal("100000"),
        quantity=10,
        buy_fill=Decimal("500"),
        sell_fill=Decimal("502"),
        entry_charges=Decimal("12"),
        exit_charges=Decimal("12"),
    )
