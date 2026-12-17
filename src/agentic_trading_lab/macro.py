"""Import-quality checks for the local 2016-2025 Federal Reserve macro snapshot."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class MacroCheckSummary:
    path: str
    total_rows: int
    duplicate_dates: int
    non_monotonic_dates: int
    both_numeric: int
    missing_one_or_both: int
    fx_only: int
    yield_only: int
    neither: int
    first_both_date: str | None
    last_both_date: str | None
    forecast_ready: bool = False


def _parse_optional_float(raw: str) -> float | None:
    value = raw.strip()
    if not value or value.upper() == "ND":
        return None
    return float(value)


def inspect_macro_csv(path: Path = Path("data/macro/2016-2025/macro.csv")) -> MacroCheckSummary:
    """Validate dates and preserve missing values as None (never zero)."""
    seen: set[date] = set()
    duplicate_dates = 0
    non_monotonic_dates = 0
    prev_date: date | None = None
    both_numeric = 0
    fx_only = 0
    yield_only = 0
    neither = 0
    first_both_date: str | None = None
    last_both_date: str | None = None
    total_rows = 0

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        expected = ["observation_date", "inr_per_usd", "us_treasury_10y_pct"]
        if reader.fieldnames != expected:
            raise ValueError(f"Unexpected CSV header {reader.fieldnames}; expected {expected}")
        for row in reader:
            total_rows += 1
            obs = date.fromisoformat(row["observation_date"].strip())
            if obs in seen:
                duplicate_dates += 1
            seen.add(obs)
            if prev_date is not None and obs <= prev_date:
                non_monotonic_dates += 1
            prev_date = obs

            fx = _parse_optional_float(row["inr_per_usd"])
            yld = _parse_optional_float(row["us_treasury_10y_pct"])
            if fx is not None and yld is not None:
                both_numeric += 1
                if first_both_date is None:
                    first_both_date = obs.isoformat()
                last_both_date = obs.isoformat()
            elif fx is not None:
                fx_only += 1
            elif yld is not None:
                yield_only += 1
            else:
                neither += 1

    return MacroCheckSummary(
        path=str(path),
        total_rows=total_rows,
        duplicate_dates=duplicate_dates,
        non_monotonic_dates=non_monotonic_dates,
        both_numeric=both_numeric,
        missing_one_or_both=fx_only + yield_only + neither,
        fx_only=fx_only,
        yield_only=yield_only,
        neither=neither,
        first_both_date=first_both_date,
        last_both_date=last_both_date,
        forecast_ready=False,
    )
