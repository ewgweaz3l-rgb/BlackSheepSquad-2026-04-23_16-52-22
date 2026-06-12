#!/usr/bin/env python3
"""Command-line runner for the backtester.

Examples:
    # Run the built-in strategies on bundled synthetic sample data:
    python run.py

    # Run on your own CSV (needs `date` and `close` columns):
    python run.py --csv data/SPY_sample.csv

    # Generate fresh synthetic data and run:
    python run.py --synthetic --days 1260 --seed 7

    # Tune frictions:
    python run.py --commission 0.001 --slippage 0.001 --cash 25000

This tool backtests rule-based strategies and compares them honestly against
buy-and-hold. It does NOT connect to any broker and places no real trades.
"""

from __future__ import annotations

import argparse
import os
import sys

# Allow running as `python run.py` from inside the backtester/ directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bt import data, engine, metrics, report  # noqa: E402
from bt.strategies import default_strategies  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(HERE, "data", "SPY_sample.csv")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Dependency-free strategy backtester (no real trading).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    src = p.add_mutually_exclusive_group()
    src.add_argument("--csv", help="Path to a CSV with date,close columns.")
    src.add_argument(
        "--synthetic",
        action="store_true",
        help="Generate synthetic data instead of loading a CSV.",
    )
    p.add_argument("--days", type=int, default=756, help="Synthetic series length.")
    p.add_argument("--seed", type=int, default=42, help="Synthetic RNG seed.")
    p.add_argument("--cash", type=float, default=10_000.0, help="Starting cash.")
    p.add_argument("--commission", type=float, default=0.0005, help="Per-trade fee (fraction).")
    p.add_argument("--slippage", type=float, default=0.0005, help="Adverse fill (fraction).")
    p.add_argument(
        "--risk-free",
        type=float,
        default=0.0,
        help="Annual risk-free rate for Sharpe (e.g. 0.05 for 5%% T-bills).",
    )
    return p.parse_args(argv)


def load_bars(args: argparse.Namespace) -> list[data.Bar]:
    if args.synthetic:
        return data.synthetic(days=args.days, seed=args.seed)
    path = args.csv or DEFAULT_CSV
    if not os.path.exists(path):
        print(f"No data file at {path}; generating synthetic data instead.\n")
        return data.synthetic(days=args.days, seed=args.seed)
    return data.load_csv(path)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    bars = load_bars(args)

    source = (
        "synthetic GBM"
        if args.synthetic or (not args.csv and not os.path.exists(DEFAULT_CSV))
        else (args.csv or DEFAULT_CSV)
    )
    print("=" * 72)
    print("  STRATEGY BACKTEST  —  no broker, no real money, just arithmetic")
    print("=" * 72)
    print(f"Data source : {source}")
    print(f"Period      : {bars[0].iso} -> {bars[-1].iso}  ({len(bars)} bars)")
    print(f"Start cash  : ${args.cash:,.2f}")
    print(f"Frictions   : {args.commission*1e4:.1f} bps commission, "
          f"{args.slippage*1e4:.1f} bps slippage per trade")
    print()

    named_metrics: list[tuple[str, metrics.Metrics]] = []
    for strat in default_strategies():
        res = engine.run(
            bars,
            strat,
            starting_cash=args.cash,
            commission=args.commission,
            slippage=args.slippage,
        )
        m = metrics.compute(res.curve, res.num_trades, risk_free_annual=args.risk_free)
        named_metrics.append((strat.name, m))

    print(report.comparison_table(named_metrics))
    print(report.verdict(named_metrics))
    print(
        "\nReminder: synthetic or single-period results prove nothing. Backtest\n"
        "on real, out-of-sample history and account for taxes before trusting\n"
        "any strategy with actual money."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
