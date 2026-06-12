"""A tiny, dependency-free backtesting toolkit.

Pure Python standard library only — no pandas, no numpy, no network.
Designed to answer one honest question about any trading idea:

    "Does this strategy actually beat just buying and holding?"

Modules:
    data        Load price series from CSV or generate synthetic data.
    metrics     Performance stats (CAGR, max drawdown, Sharpe, etc.).
    strategies  A small library of rule-based strategies.
    engine      The simulation loop (fees, slippage, equity curve).
    report      Pretty-print a comparison report.
"""

__version__ = "0.1.0"
