"""Tests for the backtester. Run with: python -m pytest  (or python run_tests.py)

Uses only unittest so it needs no third-party packages.
"""

import datetime as dt
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bt import engine, metrics
from bt.data import Bar, synthetic
from bt.strategies import BuyAndHold, BuyTheDip, SMACrossover


def const_series(prices):
    """Build a daily series from a list of prices on consecutive weekdays."""
    bars = []
    d = dt.date(2022, 1, 3)  # a Monday
    for p in prices:
        bars.append(Bar(d, float(p)))
        d += dt.timedelta(days=1)
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
    return bars


class TestMetrics(unittest.TestCase):
    def test_total_return_doubling(self):
        curve = [(dt.date(2020, 1, 1), 100.0), (dt.date(2021, 1, 1), 200.0)]
        m = metrics.compute(curve, num_trades=0)
        self.assertAlmostEqual(m.total_return, 1.0, places=6)
        # ~1 year, so CAGR ~ 100%.
        self.assertGreater(m.cagr, 0.95)
        self.assertLess(m.cagr, 1.05)

    def test_max_drawdown(self):
        vals = [100, 120, 90, 130, 60, 130]
        # Worst peak->trough is 130 -> 60 = -53.8%.
        self.assertAlmostEqual(metrics.max_drawdown(vals), 60 / 130 - 1.0, places=6)

    def test_flat_series_zero_vol(self):
        curve = [(dt.date(2020, 1, i + 1), 100.0) for i in range(5)]
        m = metrics.compute(curve, num_trades=0)
        self.assertEqual(m.annual_volatility, 0.0)
        self.assertEqual(m.sharpe, 0.0)


class TestEngine(unittest.TestCase):
    def test_buy_and_hold_tracks_price(self):
        # Price doubles; with zero costs, B&H portfolio should ~double.
        bars = const_series([100, 110, 121, 133.1, 146.41, 161.051, 200])
        res = engine.run(bars, BuyAndHold(), starting_cash=10_000.0,
                         commission=0.0, slippage=0.0)
        m = metrics.compute(res.curve, res.num_trades)
        self.assertAlmostEqual(m.end_value, 20_000.0, delta=1.0)
        self.assertEqual(res.num_trades, 1)  # one buy on day 0

    def test_no_lookahead_first_bar_value_is_start_cash(self):
        bars = const_series([50, 60, 70])
        res = engine.run(bars, BuyAndHold(), starting_cash=1_000.0,
                         commission=0.0, slippage=0.0)
        # First curve point is after buying at day 0 close -> still ~ start cash.
        self.assertAlmostEqual(res.curve[0][1], 1_000.0, delta=0.01)

    def test_costs_reduce_returns(self):
        bars = synthetic(days=300, seed=1)
        free = engine.run(bars, SMACrossover(10, 30), commission=0.0, slippage=0.0)
        costly = engine.run(bars, SMACrossover(10, 30), commission=0.01, slippage=0.01)
        m_free = metrics.compute(free.curve, free.num_trades)
        m_costly = metrics.compute(costly.curve, costly.num_trades)
        self.assertLess(m_costly.end_value, m_free.end_value)

    def test_weight_clamped_no_leverage(self):
        # A rogue strategy returning >1 must not create leverage.
        class Greedy:
            name = "Greedy 3x"
            def weight(self, bars, i):
                return 3.0
        bars = const_series([100, 110, 121])
        res = engine.run(bars, Greedy(), starting_cash=1_000.0,
                         commission=0.0, slippage=0.0)
        m = metrics.compute(res.curve, res.num_trades)
        # 10% then 10% gain at 1x -> ~21%, not 63% (which 3x would give).
        self.assertAlmostEqual(m.total_return, 0.21, delta=0.001)


class TestStrategies(unittest.TestCase):
    def test_sma_requires_fast_lt_slow(self):
        with self.assertRaises(ValueError):
            SMACrossover(200, 50)

    def test_buy_the_dip_triggers_on_drawdown(self):
        s = BuyTheDip(lookback=10, dip=0.10, recover=0.02)
        # Rise to 100, then a 15% drop should flip it invested.
        bars = const_series([90, 95, 100, 100, 85])
        # Before the drop: not invested.
        self.assertEqual(s.weight(bars, 2), 0.0)
        # After -15% from the high of 100: invested.
        self.assertEqual(s.weight(bars, 4), 1.0)

    def test_no_lookahead_contract(self):
        # Strategy decisions at i must not depend on bars beyond i.
        bars = synthetic(days=100, seed=3)
        s = SMACrossover(5, 20)
        full = s.weight(bars, 40)
        truncated = s.weight(bars[:41], 40)
        self.assertEqual(full, truncated)


class TestSynthetic(unittest.TestCase):
    def test_reproducible_with_seed(self):
        a = synthetic(days=50, seed=99)
        b = synthetic(days=50, seed=99)
        self.assertEqual([x.close for x in a], [x.close for x in b])

    def test_weekdays_only(self):
        for bar in synthetic(days=30, seed=1):
            self.assertLess(bar.date.weekday(), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
