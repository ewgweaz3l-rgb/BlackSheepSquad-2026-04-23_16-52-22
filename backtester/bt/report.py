"""Render a side-by-side comparison report to plain text.

Everything is compared against the first strategy (assumed Buy & Hold), so
the bottom line is always: did the clever strategy actually beat holding?
"""

from __future__ import annotations

from .metrics import Metrics, _pct


def comparison_table(named_metrics: list[tuple[str, Metrics]]) -> str:
    """Build an aligned text table: one column per strategy."""
    if not named_metrics:
        return "(no results)"

    labels = [label for label, _ in named_metrics[0][1].as_rows()]
    columns: list[list[str]] = []
    headers: list[str] = []
    for name, m in named_metrics:
        headers.append(name)
        columns.append([value for _, value in m.as_rows()])

    label_w = max(len(l) for l in labels + ["Metric"])
    col_w = [max(len(h), max((len(c) for c in col), default=0)) for h, col in zip(headers, columns)]

    def row(cells: list[str], widths: list[int], first: str) -> str:
        out = first.ljust(label_w)
        for cell, w in zip(cells, widths):
            out += "  " + cell.rjust(w)
        return out

    lines = [row(headers, col_w, "Metric")]
    lines.append("-" * len(lines[0]))
    for r, label in enumerate(labels):
        cells = [col[r] for col in columns]
        lines.append(row(cells, col_w, label))
    return "\n".join(lines)


def verdict(named_metrics: list[tuple[str, Metrics]]) -> str:
    """A short, honest, plain-English takeaway vs. Buy & Hold."""
    if len(named_metrics) < 2:
        return ""

    bh_name, bh = named_metrics[0]
    lines = [f"\nVerdict (vs. {bh_name}):"]
    any_beat = False
    for name, m in named_metrics[1:]:
        beat_return = m.total_return > bh.total_return
        better_risk = m.max_drawdown > bh.max_drawdown  # less negative = better
        better_sharpe = m.sharpe > bh.sharpe

        if beat_return:
            any_beat = True
        ret_delta = m.total_return - bh.total_return
        dd_delta = m.max_drawdown - bh.max_drawdown

        tag = "BEAT" if beat_return else "lost to"
        lines.append(
            f"  - {name}: {tag} buy & hold on return "
            f"({_pct(ret_delta)} vs B&H), "
            f"drawdown {_pct(dd_delta)} {'shallower' if dd_delta > 0 else 'deeper'}, "
            f"Sharpe {'higher' if better_sharpe else 'lower'} "
            f"({m.sharpe:.2f} vs {bh.sharpe:.2f})."
        )

    if not any_beat:
        lines.append(
            "\n  None of the active strategies beat buying and holding on total\n"
            "  return here. That is the *usual* result, and exactly why you\n"
            "  backtest before risking real money."
        )
    else:
        lines.append(
            "\n  A strategy 'won' on this dataset — but one backtest is not proof.\n"
            "  Re-check on real out-of-sample history, vary the parameters, and\n"
            "  remember costs/taxes before trusting it with a dollar."
        )
    return "\n".join(lines)
