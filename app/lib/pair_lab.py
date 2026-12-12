"""Pair lab maths: test any two of our ETFs on any dates, using the project's own rules.

Pure functions (no Streamlit) so they can be tested. Everything uses the frozen prices and the
shared maths in common/ (fit_spread, engle_granger_pvalue, half_life, run_backtest), so a pair
scored here gets exactly the treatment the project's pairs got. Nothing is saved.
"""
from __future__ import annotations

from itertools import combinations

import pandas as pd

from common.backtester import run_backtest
from common.spread import (compute_spread, count_mean_crossings, engle_granger_pvalue, fit_spread,
                           half_life, pair_zscore)

LAB_SPLIT = "lab"


def formation_prices(close: pd.DataFrame, etf1: str, etf2: str, start, end) -> pd.DataFrame:
    """Both ETFs' closes in [start, end], keeping only days where both have a price."""
    return close.loc[pd.Timestamp(start):pd.Timestamp(end), [etf1, etf2]].dropna()


def screen_pair(close: pd.DataFrame, etf1: str, etf2: str, start, end, cfg: dict) -> dict:
    """Fit the pair on the formation dates and check it against the project's 4-rule screen."""
    f = formation_prices(close, etf1, etf2, start, end)
    if len(f) < 60:
        raise ValueError(f"Only {len(f)} days where both {etf1} and {etf2} have prices; pick a later start.")
    fit = fit_spread(f[etf1], f[etf2])
    spread = compute_spread(f[etf1], f[etf2], fit)
    rules = cfg["pair_screening"]
    out = {
        "etf1": etf1, "etf2": etf2, "n_days": len(f),
        "alpha": fit.alpha, "beta": fit.beta, "spread_mean": fit.spread_mean, "spread_std": fit.spread_std,
        "coint_pvalue": engle_granger_pvalue(f[etf1], f[etf2]),
        "half_life": half_life(spread),
        "n_crossings": count_mean_crossings(spread, fit.spread_mean),
    }
    out["checks"] = {
        f"Cointegrated (p-value below {rules['coint_pvalue_max']:g})": out["coint_pvalue"] < rules["coint_pvalue_max"],
        f"Gap halves in {rules['half_life_min_days']:g} to {rules['half_life_max_days']:g} days":
            rules["half_life_min_days"] <= out["half_life"] <= rules["half_life_max_days"],
        f"Crosses its average at least {rules['min_mean_crossings']} times": out["n_crossings"] >= rules["min_mean_crossings"],
        "Moves the same way (beta above 0)": (out["beta"] > 0) or not rules.get("require_positive_beta", True),
    }
    out["passes"] = all(out["checks"].values())
    return out


def lab_series(close: pd.DataFrame, pair: dict, start, trade_end) -> pd.DataFrame:
    """Normalised prices and z-score from formation start to trading end, using the formation fit only."""
    from common.spread import SpreadFit

    p = close.loc[pd.Timestamp(start):pd.Timestamp(trade_end), [pair["etf1"], pair["etf2"]]].dropna()
    fit = SpreadFit(pair["alpha"], pair["beta"], pair["spread_mean"], pair["spread_std"], pair["n_days"])
    return pd.DataFrame({
        "price1_norm": 100 * p[pair["etf1"]] / p[pair["etf1"]].iloc[0],
        "price2_norm": 100 * p[pair["etf2"]] / p[pair["etf2"]].iloc[0],
        "z": pair_zscore(p[pair["etf1"]], p[pair["etf2"]], fit),
    })


def lab_backtest(close: pd.DataFrame, open_: pd.DataFrame, pair: dict, formation: tuple, trading: tuple,
                 cfg: dict, cost_mult: float = 1.0):
    """Trade this one pair through the shared backtester for one custom window. Returns (trades, equity, metrics)."""
    win = pd.DataFrame([{
        "window_id": "LAB", "formation_start": pd.Timestamp(formation[0]), "formation_end": pd.Timestamp(formation[1]),
        "trading_start": pd.Timestamp(trading[0]), "trading_end": pd.Timestamp(trading[1]), "split": LAB_SPLIT,
    }])
    row = pd.DataFrame([{
        "window_id": "LAB", "method": "lab", "etf1": pair["etf1"], "etf2": pair["etf2"],
        "alpha": pair["alpha"], "beta": pair["beta"], "spread_mean": pair["spread_mean"],
        "spread_std": pair["spread_std"], "half_life": pair["half_life"], "coint_pvalue": pair["coint_pvalue"],
        "n_crossings": pair["n_crossings"], "cluster_id": -1, "same_group": False,
    }])
    return run_backtest(row, close, open_, cfg, cost_mult=cost_mult, windows=win, splits=(LAB_SPLIT,))


def screen_group(close: pd.DataFrame, tickers: list[str], start, end, cfg: dict) -> pd.DataFrame:
    """Screen every pair among `tickers` on the formation dates. Returns one row per pair, passing pairs first."""
    rows = []
    for a, b in combinations(sorted(tickers), 2):
        try:
            r = screen_pair(close, a, b, start, end, cfg)
        except ValueError:
            continue
        rows.append({k: r[k] for k in ("etf1", "etf2", "coint_pvalue", "half_life", "n_crossings", "beta", "passes")})
    out = pd.DataFrame(rows, columns=["etf1", "etf2", "coint_pvalue", "half_life", "n_crossings", "beta", "passes"])
    return out.sort_values(["passes", "coint_pvalue"], ascending=[False, True]).reset_index(drop=True)
