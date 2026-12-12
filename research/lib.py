"""Shared helpers for the research scripts: data, entry rules, and the run log.

Every backtest any research script runs goes through run_logged(), which appends one row to
research/out/variant_log.csv. That file is the honest count of how many things we tried, which the
deflated Sharpe in 05_select.py needs.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common.config import load_config  # noqa: E402
from common.data import load_close, load_open, load_vix  # noqa: E402
from common.metrics import daily_returns  # noqa: E402
from research.engine import run_variant, with_overrides  # noqa: E402

OUT = ROOT / "research" / "out"
FIG = ROOT / "research" / "figures"
OUT.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)

cfg = load_config()
close, open_ = load_close(), load_open()
vix = load_vix().set_index("date")["vix_close"]
spy = close["SPY"]
spy_ret20 = spy.pct_change(20, fill_method=None)
pairs = pd.read_csv(ROOT / "results" / "pairs" / "selected_pairs.csv")
RT = 4 * cfg["costs"]["transaction_cost_rate"] * cfg["sizing"]["leg_notional"]  # USD 2: 2 legs in, 2 out
LOG = OUT / "variant_log.csv"


# ------------------------------------------------------------------ entry rules (signal filters)
def gap_filter(k):
    """Cost-aware entry: (|z| - exit band) x spread std x USD 1,000 >= k x round-trip cost.
    That is roughly the USD the trade makes if the gap closes, against what it costs to trade."""
    def f(ctx):
        gap = (abs(ctx["z"]) - ctx["cfg"]["signals"]["exit_z"]) * ctx["row"]["spread_std"] * \
            ctx["cfg"]["sizing"]["leg_notional"]
        return gap >= k * RT * ctx["cost_mult"]
    return f


def vix_filter(level):
    return lambda ctx: vix.get(ctx["date"], 0) <= level


def trend_filter(max_abs_spy_20d):
    """Skip when SPY moved more than x in the last 20 days (a strongly trending market)."""
    return lambda ctx: abs(spy_ret20.get(ctx["date"], 0)) <= max_abs_spy_20d


def zcap(cap):
    return lambda ctx: abs(ctx["z"]) <= cap


def recheck_filter(lookback=120, max_hl=60):
    """Mid-window re-check: the pair's frozen spread must still pull back (half-life <= max_hl days)
    over the last `lookback` days up to the signal date. Uses past prices only."""
    from common.spread import half_life

    def f(ctx):
        r = ctx["row"]
        px = close.loc[:ctx["date"], [r["etf1"], r["etf2"]]].tail(lookback)
        s = np.log(px[r["etf1"]]) - r["alpha"] - r["beta"] * np.log(px[r["etf2"]])
        hl = half_life(s)
        return np.isfinite(hl) and hl <= max_hl
    return f


def both(*fs):
    return lambda ctx: all(f(ctx) for f in fs)


# ------------------------------------------------------------------ pair filters
def pf_halflife(lo, hi):
    return lambda p: p[(p.half_life >= lo) & (p.half_life <= hi)]


def pf_min_std(s):
    return lambda p: p[p.spread_std >= s]


def pf_beta(lo, hi):
    return lambda p: p[(p.beta >= lo) & (p.beta <= hi)]


def pf_pvalue(pmax):
    return lambda p: p[p.coint_pvalue < pmax]


def pf_diff_group():
    return lambda p: p[~p.same_group.astype(bool)]


# ------------------------------------------------------------------ running and logging
def run_spec(spec: dict, method: str, split: str, cost_mult: float = 1.0, predictions=None, threshold=None):
    c = with_overrides(cfg, **spec.get("cfg", {}))
    kw = {k: spec[k] for k in ("sizing", "hedge", "lookback", "delta", "hold_halflife_k", "target_std") if k in spec}
    if "filter" in spec:
        kw["signal_filter"] = spec["filter"]
    if "pairs" in spec:
        kw["pair_filter"] = spec["pairs"]
    return run_variant(pairs[pairs.method == method], close, open_, c, splits=(split,), cost_mult=cost_mult,
                       predictions=predictions, threshold=threshold, **kw)


def summarise(name, family, method, split, cost_mult, trades, equity, m, stage):
    ex = m["exit_reasons"]
    n = max(m["n_trades"], 1)
    rets = daily_returns(equity["equity"], cfg["sizing"]["starting_capital"])
    return {"stage": stage, "family": family, "variant": name, "method": method, "split": split,
            "cost_mult": cost_mult, "total_return": m["total_return"], "sharpe": m["sharpe"],
            "daily_sharpe": float(rets.mean() / rets.std(ddof=1)) if rets.std() > 0 else 0.0,
            "skew": float(rets.skew()), "kurtosis": float(rets.kurt() + 3), "n_days": len(rets),
            "max_drawdown": m["max_drawdown"], "n_trades": m["n_trades"], "win_rate": m["win_rate"],
            "avg_net_pnl": m["avg_net_pnl_per_trade"],
            "gross_pnl": float(trades.gross_pnl.sum()) if len(trades) else 0.0,
            "costs": m["total_transaction_costs"] + m["total_borrow_costs"],
            "converge_pct": ex.get("converge", 0) / n, "stop_pct": ex.get("stop", 0) / n,
            "timeout_pct": ex.get("timeout", 0) / n}


def run_logged(name, family, spec, method, split, cost_mult=1.0, stage="", **kw):
    t, e, m = run_spec(spec, method, split, cost_mult, **kw)
    row = summarise(name, family, method, split, cost_mult, t, e, m, stage)
    pd.DataFrame([row]).to_csv(LOG, mode="a", header=not LOG.exists(), index=False)
    return row, t, e


def reset_log(stage):
    """Drop earlier rows of this stage so re-running a script doesn't double count."""
    if LOG.exists():
        df = pd.read_csv(LOG)
        df[df.stage != stage].to_csv(LOG, index=False)


def to_md(df: pd.DataFrame, floatfmt: str = "{:.2f}") -> str:
    """Markdown table without extra packages (requirements.txt is Lincoln's)."""
    d = df.reset_index() if not isinstance(df.index, pd.RangeIndex) else df
    cols = [str(c) for c in d.columns]
    fmt = lambda v: floatfmt.format(v) if isinstance(v, (float, np.floating)) and np.isfinite(v) else str(v)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in d.itertuples(index=False)]
    return "\n".join(lines)
