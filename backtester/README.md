# Backtester 🐑📈

A tiny, **dependency-free** strategy backtester. Pure Python standard library —
no pandas, no numpy, no internet, no broker connection. It exists to answer one
honest question about any trading idea:

> **"Does this strategy actually beat just buying and holding?"**

The answer, most of the time, is *no* — and finding that out here costs you
nothing instead of real money.

> ⚠️ **This tool places no real trades and connects to no brokerage.** It is for
> learning, designing, and stress-testing strategies on historical or synthetic
> data *before* anything touches a live account. See "Real money" below.

## Quick start

No install needed (Python 3.10+):

```bash
cd backtester

# Run the built-in strategies on the bundled sample data:
python run.py

# Run on your own price history (CSV with `date` and `close` columns):
python run.py --csv data/SPY_sample.csv

# Generate fresh synthetic data and run:
python run.py --synthetic --days 1260 --seed 7

# Model heavier trading frictions and a 5% risk-free rate:
python run.py --commission 0.001 --slippage 0.001 --risk-free 0.05

# Run the tests:
python run_tests.py
```

## What you get

A side-by-side comparison of each strategy against **Buy & Hold**, with the
metrics that actually matter:

| Metric | Why it matters |
|---|---|
| Total return / CAGR | How much you made (annualized). |
| Annual volatility | How bumpy the ride was. |
| Sharpe ratio | Return per unit of risk (vs. cash, if you set `--risk-free`). |
| Max drawdown | The worst peak-to-trough loss — the number that makes people panic-sell. |
| Calmar ratio | CAGR per unit of max drawdown. |
| Trades executed | Turnover — more trades means more fees and taxes. |

…plus a plain-English **verdict** telling you whether anything beat holding.

## The strategies included

All live in `bt/strategies.py`. Each just outputs a *target weight* (0 = all
cash, 1 = fully invested); the engine turns weight changes into trades.

- **Buy & Hold** — the benchmark. Always 100% invested.
- **SMA Crossover** — trend-following; invested when the fast moving average is
  above the slow one.
- **Buy the Dip** — mean-reversion; buys after a drop from recent highs, trims
  on recovery (with hysteresis so it doesn't thrash).
- **Momentum Threshold** — invested only when trailing return is positive.

## Write your own strategy

Add a class with a `name` and a `weight(bars, i)` method that returns a number
in `[0, 1]` using **only** data up to index `i`:

```python
class AbovePrevClose:
    name = "Above yesterday's close"
    def weight(self, bars, i):
        if i == 0:
            return 0.0
        return 1.0 if bars[i].close > bars[i - 1].close else 0.0
```

Then add it to `default_strategies()` in `bt/strategies.py`, or import and pass
it to `engine.run()` directly.

## How honest is the simulation?

Deliberately conservative, because frictionless backtests flatter high-turnover
strategies and lie to you:

- **Commission** and **slippage** are charged on every trade (default 5 bps each).
- **No lookahead**: a strategy may only see bars up to "today". This is enforced
  and tested (`test_no_lookahead_contract`).
- **No leverage / no shorting**: target weight is clamped to `[0, 1]`.
- A **rebalance band** avoids churning on tiny weight changes.

What it does **not** model (so don't over-trust results): taxes, dividends,
bid/ask spread dynamics, market impact of large orders, survivorship bias in
your data, and regime changes. Treat every backtest as a hypothesis, not a
promise.

## Use real data

The bundled `data/SPY_sample.csv` is **synthetic** (geometric Brownian motion) —
great for testing the plumbing, useless for drawing conclusions. To learn
anything real, drop in actual historical prices as a CSV:

```
date,close
2020-01-02,300.35
2020-01-03,297.43
...
```

You can export this from most market-data providers. Always test on data your
strategy hasn't been tuned on (out-of-sample).

## Real money

This repo's backtester is the *workshop*. If you later want to act on a strategy:

1. **Paper trade** it first (fake money, live conditions) for weeks/months.
2. Execute only in an environment **you** control (your local machine), never an
   ephemeral cloud container.
3. Keep yourself in the loop — automation amplifies bad strategies as fast as
   good ones.

Passive-income-grade returns come from **capital × time × not blowing up**, far
more than from clever trading. A backtester's main gift is helping you *avoid*
the ideas that would have lost money.

## Layout

```
backtester/
├── run.py              # CLI entry point
├── run_tests.py        # runs the suite with stdlib unittest (no pytest needed)
├── bt/
│   ├── data.py         # CSV loading + synthetic data generation
│   ├── metrics.py      # CAGR, Sharpe, drawdown, etc.
│   ├── strategies.py   # the strategy library
│   ├── engine.py       # the simulation loop (fees, slippage, equity curve)
│   └── report.py       # comparison table + plain-English verdict
├── tests/
│   └── test_backtester.py
└── data/
    └── SPY_sample.csv  # synthetic sample series
```
