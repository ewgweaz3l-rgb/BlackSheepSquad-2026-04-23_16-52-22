"""A small library of rule-based strategies.

A Strategy maps market history -> a *target weight* in the risky asset,
where 0.0 means "all cash" and 1.0 means "fully invested". The engine is
responsible for turning weight changes into trades (with fees/slippage).

The cardinal rule enforced here: a strategy may only look at bars up to and
including the current index `i`. Peeking at `bars[i+1]` is lookahead bias and
is the single most common way backtests lie to you.
"""

from __future__ import annotations

from typing import Protocol

from .data import Bar


class Strategy(Protocol):
    name: str

    def weight(self, bars: list[Bar], i: int) -> float:
        """Target weight in [0, 1] for the close of bars[i]."""
        ...


class BuyAndHold:
    """The benchmark everything must beat. Always 100% invested."""

    name = "Buy & Hold"

    def weight(self, bars: list[Bar], i: int) -> float:
        return 1.0


class SMACrossover:
    """Trend-following: invested when fast SMA is above slow SMA, else cash.

    Classic, simple, and a good teaching example of how a "smart" rule
    usually just trades costs for a smoother ride — rarely free alpha.
    """

    def __init__(self, fast: int = 50, slow: int = 200):
        if fast >= slow:
            raise ValueError("fast window must be shorter than slow window")
        self.fast = fast
        self.slow = slow
        self.name = f"SMA {fast}/{slow} Crossover"

    def weight(self, bars: list[Bar], i: int) -> float:
        if i + 1 < self.slow:
            return 0.0  # not enough history yet -> stay in cash
        fast_avg = _sma(bars, i, self.fast)
        slow_avg = _sma(bars, i, self.slow)
        return 1.0 if fast_avg > slow_avg else 0.0


class BuyTheDip:
    """Mean-reversion: go in after a drop, trim after a run-up.

    Fully invested once price is `dip` below its recent high; back to cash
    once it recovers to `recover` below the high. The gap creates hysteresis
    so you don't thrash on every wiggle.
    """

    def __init__(self, lookback: int = 50, dip: float = 0.10, recover: float = 0.02):
        if not 0 < recover < dip < 1:
            raise ValueError("require 0 < recover < dip < 1")
        self.lookback = lookback
        self.dip = dip
        self.recover = recover
        self.name = f"Buy the Dip (-{int(dip*100)}% / {lookback}d)"
        self._invested = False

    def weight(self, bars: list[Bar], i: int) -> float:
        lo = max(0, i - self.lookback + 1)
        recent_high = max(b.close for b in bars[lo : i + 1])
        if recent_high <= 0:
            return 0.0
        drawdown = bars[i].close / recent_high - 1.0
        if drawdown <= -self.dip:
            self._invested = True
        elif drawdown >= -self.recover:
            self._invested = False
        return 1.0 if self._invested else 0.0


class MomentumThreshold:
    """Time-series momentum: invested only when trailing return is positive.

    Invests when the `lookback`-day return exceeds `threshold`, else cash.
    A bare-bones version of the well-documented momentum effect.
    """

    def __init__(self, lookback: int = 126, threshold: float = 0.0):
        self.lookback = lookback
        self.threshold = threshold
        self.name = f"Momentum ({lookback}d > {threshold:+.0%})"

    def weight(self, bars: list[Bar], i: int) -> float:
        if i < self.lookback:
            return 0.0
        past = bars[i - self.lookback].close
        if past <= 0:
            return 0.0
        trailing = bars[i].close / past - 1.0
        return 1.0 if trailing > self.threshold else 0.0


def _sma(bars: list[Bar], i: int, window: int) -> float:
    """Simple moving average of closes over the `window` bars ending at i."""
    lo = i - window + 1
    if lo < 0:
        lo = 0
    chunk = bars[lo : i + 1]
    return sum(b.close for b in chunk) / len(chunk)


# Convenient registry for the CLI.
def default_strategies() -> list[Strategy]:
    return [
        BuyAndHold(),
        SMACrossover(50, 200),
        BuyTheDip(lookback=50, dip=0.10, recover=0.02),
        MomentumThreshold(lookback=126, threshold=0.0),
    ]
