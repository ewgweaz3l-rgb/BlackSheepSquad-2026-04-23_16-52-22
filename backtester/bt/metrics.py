"""Performance metrics computed from an equity curve.

An "equity curve" is a list of (date, portfolio_value) points produced by
the engine. Everything here is pure arithmetic over that curve.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass

TRADING_DAYS_PER_YEAR = 252


@dataclass
class Metrics:
    start_value: float
    end_value: float
    total_return: float          # fraction, e.g. 0.42 == +42%
    cagr: float                  # annualized return, fraction
    annual_volatility: float     # annualized stdev of daily returns
    sharpe: float                # risk-free assumed 0 unless provided
    max_drawdown: float          # most negative peak-to-trough, fraction (<=0)
    calmar: float                # cagr / abs(max_drawdown)
    num_days: int
    num_trades: int

    def as_rows(self) -> list[tuple[str, str]]:
        """Human-readable (label, value) pairs for printing."""
        return [
            ("Start value", f"${self.start_value:,.2f}"),
            ("End value", f"${self.end_value:,.2f}"),
            ("Total return", _pct(self.total_return)),
            ("CAGR (annualized)", _pct(self.cagr)),
            ("Annual volatility", _pct(self.annual_volatility)),
            ("Sharpe ratio", f"{self.sharpe:,.2f}"),
            ("Max drawdown", _pct(self.max_drawdown)),
            ("Calmar ratio", f"{self.calmar:,.2f}"),
            ("Trading days", f"{self.num_days:,}"),
            ("Trades executed", f"{self.num_trades:,}"),
        ]


def _pct(x: float) -> str:
    return f"{x * 100:+.2f}%"


def daily_returns(values: list[float]) -> list[float]:
    """Simple period-over-period returns from a value series."""
    out: list[float] = []
    for prev, cur in zip(values, values[1:]):
        if prev == 0:
            out.append(0.0)
        else:
            out.append(cur / prev - 1.0)
    return out


def max_drawdown(values: list[float]) -> float:
    """Largest peak-to-trough decline as a (negative) fraction."""
    peak = -math.inf
    worst = 0.0
    for v in values:
        if v > peak:
            peak = v
        if peak > 0:
            dd = v / peak - 1.0
            if dd < worst:
                worst = dd
    return worst


def compute(
    curve: list[tuple[dt.date, float]],
    num_trades: int,
    risk_free_annual: float = 0.0,
) -> Metrics:
    """Turn an equity curve into a Metrics summary.

    `risk_free_annual` lets you net out e.g. T-bill yield in the Sharpe
    calculation — the honest benchmark is "did you beat cash?".
    """
    if len(curve) < 2:
        raise ValueError("need at least two points to compute metrics")

    dates = [d for d, _ in curve]
    values = [v for _, v in curve]

    start_value = values[0]
    end_value = values[-1]
    total_return = end_value / start_value - 1.0

    years = max((dates[-1] - dates[0]).days / 365.25, 1e-9)
    if start_value > 0 and end_value > 0:
        cagr = (end_value / start_value) ** (1.0 / years) - 1.0
    else:
        cagr = -1.0

    rets = daily_returns(values)
    mean = sum(rets) / len(rets) if rets else 0.0
    if len(rets) > 1:
        var = sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)
        std = math.sqrt(var)
    else:
        std = 0.0

    annual_vol = std * math.sqrt(TRADING_DAYS_PER_YEAR)
    rf_daily = risk_free_annual / TRADING_DAYS_PER_YEAR
    if std > 0:
        sharpe = (mean - rf_daily) / std * math.sqrt(TRADING_DAYS_PER_YEAR)
    else:
        sharpe = 0.0

    mdd = max_drawdown(values)
    calmar = cagr / abs(mdd) if mdd < 0 else math.inf if cagr > 0 else 0.0

    return Metrics(
        start_value=start_value,
        end_value=end_value,
        total_return=total_return,
        cagr=cagr,
        annual_volatility=annual_vol,
        sharpe=sharpe,
        max_drawdown=mdd,
        calmar=calmar,
        num_days=len(values),
        num_trades=num_trades,
    )
