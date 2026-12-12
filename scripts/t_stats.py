"""t-statistics for every saved backtest: is the average daily return really above zero?

Read-only: loads the saved equity curves (results/baselines, results/phase4, results/phase5) and
writes one small table, results/stats/t_stats.csv. It never reruns a backtest, never touches the
frozen config or model, and never reruns the test.

    python -m scripts.t_stats

Two versions of the t-stat are reported:
- simple:      mean daily return / (std / sqrt(days)). Assumes each day is independent.
- newey_west:  the same mean, with a standard error that allows for days being linked
               (a 20-day trade makes neighbouring days' returns related). This is the fairer one.
A |t| above about 2 (p below 0.05) would suggest the average is not zero by luck.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from common.config import REPO_ROOT, load_config
from common.metrics import daily_returns

RESULTS = REPO_ROOT / "results"
STRATEGIES = ["ml_filtered", "ml_nofilter", "coint", "distance", "cash"]


def equity_file(strategy: str, split: str, cost: int):
    if split == "test":
        f = RESULTS / "phase5" / f"{strategy}_{cost}x" / "equity.parquet"
    elif strategy == "ml_filtered":
        f = RESULTS / "phase4" / "validation_equity.parquet" if (split == "val" and cost == 1) else None
    else:
        f = RESULTS / "baselines" / f"{strategy}_{split}_{cost}x" / "equity.parquet"
    return f if f is not None and f.exists() else None


def newey_west_lags(n: int) -> int:
    """Standard rule of thumb: floor(4 * (n / 100) ** (2/9))."""
    return int(math.floor(4 * (n / 100) ** (2 / 9)))


def t_stats(returns: pd.Series) -> dict:
    r = returns.dropna().to_numpy(dtype=float)
    n = len(r)
    out = {"n_days": n, "mean_daily_return": float(r.mean()) if n else np.nan}
    if n < 3 or r.std(ddof=1) == 0:
        return out | {"t_simple": np.nan, "p_simple": np.nan, "t_newey_west": np.nan,
                      "p_newey_west": np.nan, "nw_lags": np.nan}
    t_simple = r.mean() / (r.std(ddof=1) / math.sqrt(n))
    lags = newey_west_lags(n)
    fit = sm.OLS(r, np.ones(n)).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return out | {
        "t_simple": float(t_simple),
        "p_simple": float(2 * stats.t.sf(abs(t_simple), df=n - 1)),
        "t_newey_west": float(fit.tvalues[0]),
        "p_newey_west": float(fit.pvalues[0]),
        "nw_lags": lags,
    }


def build_table() -> pd.DataFrame:
    start = float(load_config()["sizing"]["starting_capital"])
    rows = []
    for split in ["train", "val", "test"]:
        for cost in [1, 2, 4]:
            for s in STRATEGIES:
                f = equity_file(s, split, cost)
                if f is None:
                    continue
                eq = pd.read_parquet(f)["equity"]
                rows.append({"strategy": s, "split": split, "cost_mult": float(cost),
                             **t_stats(daily_returns(eq, start))})
    return pd.DataFrame(rows)


def main() -> None:
    out = RESULTS / "stats"
    out.mkdir(parents=True, exist_ok=True)
    table = build_table()
    table.to_csv(out / "t_stats.csv", index=False)
    show = table[table.cost_mult == 1.0][["strategy", "split", "n_days", "t_simple", "t_newey_west", "p_newey_west"]]
    print(show.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
