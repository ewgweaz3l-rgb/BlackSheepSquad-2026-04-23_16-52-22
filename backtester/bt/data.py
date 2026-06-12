"""Price data: load from CSV, or generate synthetic series for testing.

A "series" here is just a list of Bar objects sorted oldest -> newest.
Keeping the data model dead simple keeps the whole toolkit dependency-free.
"""

from __future__ import annotations

import csv
import datetime as dt
import math
import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Bar:
    """One day of price data for a single instrument."""

    date: dt.date
    close: float

    @property
    def iso(self) -> str:
        return self.date.isoformat()


def load_csv(path: str, date_col: str = "date", price_col: str = "close") -> list[Bar]:
    """Load a price series from a CSV file.

    The CSV must have a header row containing `date_col` and `price_col`.
    Dates are parsed as ISO (YYYY-MM-DD). Rows are returned sorted by date.
    """
    bars: list[Bar] = []
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: empty or header-less CSV")
        missing = {date_col, price_col} - set(reader.fieldnames)
        if missing:
            raise ValueError(
                f"{path}: missing column(s) {sorted(missing)}; "
                f"found {reader.fieldnames}"
            )
        for i, row in enumerate(reader, start=2):  # line 1 is the header
            raw_date = row[date_col].strip()
            raw_price = row[price_col].strip()
            if not raw_date or not raw_price:
                continue  # skip blank rows quietly
            try:
                date = dt.date.fromisoformat(raw_date)
                close = float(raw_price)
            except ValueError as exc:
                raise ValueError(f"{path}:{i}: bad row {row!r}: {exc}") from exc
            bars.append(Bar(date, close))

    if not bars:
        raise ValueError(f"{path}: no usable rows")
    bars.sort(key=lambda b: b.date)
    return bars


def synthetic(
    days: int = 756,  # ~3 trading years
    start: float = 100.0,
    annual_drift: float = 0.08,
    annual_vol: float = 0.18,
    start_date: dt.date | None = None,
    seed: int | None = 42,
) -> list[Bar]:
    """Generate a synthetic daily price series via geometric Brownian motion.

    Defaults roughly resemble a broad equity index (8% drift, 18% vol).
    Use a fixed `seed` for reproducible runs; pass seed=None for fresh noise.

    This is for *plumbing and sanity checks only* — synthetic data cannot
    tell you whether a strategy works on real markets. Backtest on real
    history (and out-of-sample) before trusting any result.
    """
    rng = random.Random(seed)
    trading_days_per_year = 252
    mu = annual_drift / trading_days_per_year
    sigma = annual_vol / math.sqrt(trading_days_per_year)

    if start_date is None:
        # End "today-ish" so the series feels current.
        start_date = dt.date(2021, 1, 4)

    bars: list[Bar] = []
    price = start
    date = start_date
    for _ in range(days):
        bars.append(Bar(date, round(price, 4)))
        shock = rng.gauss(0.0, 1.0)
        # GBM daily step: drift minus the variance-correction term.
        price *= math.exp((mu - 0.5 * sigma * sigma) + sigma * shock)
        date = _next_weekday(date)
    return bars


def _next_weekday(date: dt.date) -> dt.date:
    """Advance to the next Mon-Fri date (markets are closed on weekends).

    Holidays are ignored — this is synthetic data, not a real calendar.
    """
    nxt = date + dt.timedelta(days=1)
    while nxt.weekday() >= 5:  # 5 = Sat, 6 = Sun
        nxt += dt.timedelta(days=1)
    return nxt


def write_csv(bars: list[Bar], path: str) -> None:
    """Write a series back out to CSV (handy for regenerating sample data)."""
    with open(path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["date", "close"])
        for b in bars:
            writer.writerow([b.iso, b.close])
