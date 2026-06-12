"""The backtest engine: walk the price series, follow the strategy, track value.

Trading model (intentionally conservative — optimistic backtests are how
people lose money):

  * Each day we read the strategy's target weight using data up to *today's*
    close, then rebalance toward it at today's close.
  * Trades pay a commission (fraction of traded notional) plus slippage
    (the price moves against you by a fraction of the trade). Both default
    to small but non-zero values, because frictionless backtests flatter
    high-turnover strategies enormously.
  * No leverage, no shorting: weight is clamped to [0, 1].
  * `rebalance_band` avoids churning on tiny weight changes.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from .data import Bar
from .strategies import Strategy


@dataclass
class BacktestResult:
    strategy_name: str
    curve: list[tuple[dt.date, float]] = field(default_factory=list)
    num_trades: int = 0
    total_costs: float = 0.0  # cumulative commissions + slippage paid


def run(
    bars: list[Bar],
    strategy: Strategy,
    starting_cash: float = 10_000.0,
    commission: float = 0.0005,   # 5 bps per trade (notional)
    slippage: float = 0.0005,     # 5 bps adverse fill
    rebalance_band: float = 0.02,  # ignore weight moves smaller than 2%
) -> BacktestResult:
    """Simulate `strategy` over `bars` and return the equity curve + stats."""
    if len(bars) < 2:
        raise ValueError("need at least two bars to backtest")

    cash = starting_cash
    shares = 0.0
    cur_weight = 0.0
    result = BacktestResult(strategy_name=strategy.name)

    for i, bar in enumerate(bars):
        price = bar.close
        portfolio = cash + shares * price

        target = strategy.weight(bars, i)
        target = min(1.0, max(0.0, target))  # no leverage, no shorting

        # Only trade if the move is big enough to clear the band.
        if abs(target - cur_weight) >= rebalance_band or _is_full_exit(target, cur_weight):
            desired_value = target * portfolio
            current_value = shares * price
            delta_value = desired_value - current_value  # +buy / -sell

            if abs(delta_value) > 1e-9:
                fill_price = _apply_slippage(price, delta_value, slippage)
                traded_shares = delta_value / fill_price
                cost = abs(delta_value) * commission

                shares += traded_shares
                cash -= traded_shares * fill_price  # spend on buy, receive on sell
                cash -= cost

                result.num_trades += 1
                result.total_costs += cost + abs(traded_shares * (fill_price - price))
                cur_weight = target

        result.curve.append((bar.date, cash + shares * price))

    return result


def _apply_slippage(price: float, delta_value: float, slippage: float) -> float:
    """Worsen the fill price: pay more when buying, receive less when selling."""
    if delta_value > 0:       # buying -> price ticks up against us
        return price * (1.0 + slippage)
    return price * (1.0 - slippage)  # selling -> price ticks down against us


def _is_full_exit(target: float, cur_weight: float) -> bool:
    """Always honor a move fully into or out of cash, even if under the band.

    Otherwise a strategy that says "go to cash" could be ignored for being
    a small step, defeating the point of a risk-off signal.
    """
    return (target == 0.0 and cur_weight > 0.0) or (target == 1.0 and cur_weight < 1.0)
