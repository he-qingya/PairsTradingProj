"""Pair statistics and the B2 Step 4 screen (cointegration, half-life, mean crossings, positive beta).

Every number here comes from the FORMATION window only (Rule 1). All the maths is
imported from common/spread.py, so these alpha, beta, mean and std are exactly the
ones the backtester and the labels use.

The expensive part is the Engle-Granger test (about 0.02 s per pair). We run it once
for every eligible pair in a window and reuse the result for every method:
  * ml       = pairs inside the same OPTICS cluster that pass the screen
  * coint    = every pair that passes the screen (no clustering)
  * distance = the 20 pairs with the smallest SSD (no screen)
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd

from common.config import load_config
from common.spread import (compute_spread, count_mean_crossings, engle_granger_pvalue,
                           fit_spread, half_life)

STAT_COLUMNS = ["window_id", "etf1", "etf2", "alpha", "beta", "spread_mean", "spread_std",
                "half_life", "coint_pvalue", "n_crossings", "ssd"]


def eligible_tickers(close_formation: pd.DataFrame) -> list[str]:
    """ETFs with a price on every day of the formation window (B2 Step 2)."""
    full = close_formation.notna().all()
    return sorted(full[full].index.tolist())


def ordered_pairs(tickers: list[str]) -> list[tuple[str, str]]:
    """Every pair once, with etf1 the alphabetically first ticker."""
    return list(combinations(sorted(tickers), 2))


def ssd(p1: pd.Series, p2: pd.Series) -> float:
    """Sum of squared differences of prices rescaled to start at 1 (distance method)."""
    n1 = p1 / p1.iloc[0]
    n2 = p2 / p2.iloc[0]
    return float(((n1 - n2) ** 2).sum())


def pair_stats(window_id: str, close_formation: pd.DataFrame, etf1: str, etf2: str) -> dict:
    """All formation-window statistics for one pair."""
    p1, p2 = close_formation[etf1], close_formation[etf2]
    fit = fit_spread(p1, p2)
    spread = compute_spread(p1, p2, fit)
    return {
        "window_id": window_id, "etf1": etf1, "etf2": etf2,
        "alpha": fit.alpha, "beta": fit.beta,
        "spread_mean": fit.spread_mean, "spread_std": fit.spread_std,
        "half_life": half_life(spread),
        "coint_pvalue": engle_granger_pvalue(p1, p2),
        "n_crossings": count_mean_crossings(spread, fit.spread_mean),
        "ssd": ssd(p1, p2),
    }


def window_pair_stats(window_id: str, close_formation: pd.DataFrame) -> pd.DataFrame:
    """Statistics for every eligible pair in one formation window."""
    tickers = eligible_tickers(close_formation)
    f = close_formation[tickers]
    rows = [pair_stats(window_id, f, a, b) for a, b in ordered_pairs(tickers)]
    return pd.DataFrame(rows, columns=STAT_COLUMNS)


def reject_reasons(stats: pd.DataFrame, cfg: dict | None = None) -> pd.Series:
    """Why each pair fails the B2 Step 4 screen. Empty string means it passes.

    Several reasons are joined with '; ' so the slides can count each failure type.
    """
    cfg = cfg or load_config()
    s = cfg["pair_screening"]
    p_fail = ~(stats["coint_pvalue"] < s["coint_pvalue_max"])
    hl = stats["half_life"]
    hl_fail = ~((hl >= s["half_life_min_days"]) & (hl <= s["half_life_max_days"]))
    cross_fail = ~(stats["n_crossings"] >= s["min_mean_crossings"])
    # Lincoln's decision (12 Dec 2026): with equal-dollar legs a negative-beta pair doubles
    # the market bet instead of hedging it, so it is rejected (see docs/DIARY.md).
    beta_fail = (~(stats["beta"] > 0) if s.get("require_positive_beta", False)
                 else np.zeros(len(stats), dtype=bool))

    parts = [
        np.where(p_fail, f"coint p >= {s['coint_pvalue_max']}", ""),
        np.where(hl_fail, f"half-life outside {s['half_life_min_days']}-{s['half_life_max_days']} days", ""),
        np.where(cross_fail, f"fewer than {s['min_mean_crossings']} mean crossings", ""),
        np.where(beta_fail, "beta not positive (ETFs move in opposite directions)", ""),
    ]
    joined = ["; ".join(p for p in reasons if p) for reasons in zip(*parts)]
    return pd.Series(joined, index=stats.index, dtype="object")


def passes_screen(stats: pd.DataFrame, cfg: dict | None = None) -> pd.Series:
    """True where a pair passes every test in the screen."""
    return reject_reasons(stats, cfg) == ""
