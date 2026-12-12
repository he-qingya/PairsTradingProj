"""Cached loaders for every saved file the app shows.

The app only READS saved files. It never downloads data, never trains a model and never
writes into data/ or results/. Every page (Lincoln's, Qingya's and Syahid's) loads through
these functions so each file is read once per server and cached.

    from app.lib import data
    close = data.close()                       # prices, rows = dates, columns = tickers
    pairs = data.selected_pairs()              # results/pairs/selected_pairs.csv
    trades = data.trades("ml_filtered", "test") # saved backtest trades
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from common import data as common_data
from common.config import REPO_ROOT, load_config

RESULTS = REPO_ROOT / "results"

# Every strategy the app can show, in display order, with a plain-English name.
STRATEGIES = {
    "ml_filtered": "ML pairs + trade filter (our strategy)",
    "ml_nofilter": "ML pairs, no filter",
    "coint": "Cointegration only",
    "distance": "Distance (textbook)",
    "cash": "Cash (do nothing)",
}
SPLITS = {"train": "Train (2012-2020)", "val": "Validation (2021-2023)", "test": "Final test (2024-4 Dec 2026)"}


def _exists(path: Path) -> bool:
    return path.exists()


# ---------- frozen inputs (Phase I and II) ----------

@st.cache_data(show_spinner=False)
def config() -> dict:
    return load_config()


@st.cache_data(show_spinner=False)
def close() -> pd.DataFrame:
    return common_data.load_close()


@st.cache_data(show_spinner=False)
def open_() -> pd.DataFrame:
    return common_data.load_open()


@st.cache_data(show_spinner=False)
def universe() -> pd.DataFrame:
    return common_data.load_universe()


@st.cache_data(show_spinner=False)
def windows() -> pd.DataFrame:
    return common_data.load_windows()


@st.cache_data(show_spinner=False)
def vix() -> pd.DataFrame:
    return common_data.load_vix()


@st.cache_data(show_spinner=False)
def selected_pairs() -> pd.DataFrame:
    return pd.read_csv(RESULTS / "pairs" / "selected_pairs.csv")


@st.cache_data(show_spinner=False)
def clusters() -> pd.DataFrame:
    """Each ETF's cluster per window and clusterer: window_id, clusterer, ticker, cluster_id (-1 = no group)."""
    return pd.read_csv(RESULTS / "pairs" / "clusters.csv")


@st.cache_data(show_spinner=False)
def cluster_comparison() -> pd.DataFrame:
    return pd.read_csv(RESULTS / "pairs" / "cluster_comparison.csv")


@st.cache_data(show_spinner=False)
def tests_summary() -> pd.DataFrame:
    return pd.read_csv(RESULTS / "pairs" / "tests_summary.csv")


# ---------- backtest results (Phase III, IV, V) ----------

def _result_dir(strategy: str, split: str, cost_mult: int) -> Path | None:
    """Where the saved backtest for one strategy / split / cost level lives, or None.

    train and val: results/baselines/<strategy>_<split>_<n>x (no filter; Phase III)
    val, ml_filtered: results/phase4 (Qingya's validation run, 1x only)
    test: results/phase5/<strategy>_<n>x (the one final test; Phase V)
    """
    if split == "test":
        d = RESULTS / "phase5" / f"{strategy}_{cost_mult}x"
        return d if d.exists() else None
    if strategy == "ml_filtered":
        return RESULTS / "phase4" if (split == "val" and cost_mult == 1) else None
    d = RESULTS / "baselines" / f"{strategy}_{split}_{cost_mult}x"
    return d if d.exists() else None


@st.cache_data(show_spinner=False)
def trades(strategy: str, split: str, cost_mult: int = 1) -> pd.DataFrame | None:
    """Saved trades (one row per trade, after costs), or None if that run does not exist."""
    d = _result_dir(strategy, split, cost_mult)
    if d is None:
        return None
    f = d / ("validation_trades.parquet" if d.name == "phase4" else "trades.parquet")
    return pd.read_parquet(f) if f.exists() else None


@st.cache_data(show_spinner=False)
def equity(strategy: str, split: str, cost_mult: int = 1) -> pd.DataFrame | None:
    """Saved daily account value (index = date, column equity), or None."""
    d = _result_dir(strategy, split, cost_mult)
    if d is None:
        return None
    f = d / ("validation_equity.parquet" if d.name == "phase4" else "equity.parquet")
    return pd.read_parquet(f) if f.exists() else None


@st.cache_data(show_spinner=False)
def scoreboard() -> pd.DataFrame:
    """One row per strategy x split x cost level with the headline metrics.

    Train/val rows come from results/baselines/summary.csv (Phase III), the validation
    ML-filter row from results/phase4/validation_summary.json (Phase IV), and the test rows
    from results/phase5/strategy_summary.csv (Phase V).
    """
    cols = ["strategy", "split", "cost_mult", "total_return", "annual_return", "sharpe",
            "max_drawdown", "n_trades", "win_rate", "avg_holding_days"]
    base = pd.read_csv(RESULTS / "baselines" / "summary.csv")
    rows = [base[cols]]

    p4 = RESULTS / "phase4" / "validation_summary.json"
    if p4.exists():
        m = json.loads(p4.read_text())
        bt = m["validation_filtered"]
        rows.append(pd.DataFrame([{
            "strategy": "ml_filtered", "split": "val", "cost_mult": 1.0,
            **{k: bt.get(k) for k in cols if k not in ("strategy", "split", "cost_mult")},
        }]))

    p5 = RESULTS / "phase5" / "strategy_summary.csv"
    if p5.exists():
        test = pd.read_csv(p5).assign(split="test")
        rows.append(test[cols])
    out = pd.concat(rows, ignore_index=True)
    out["cost_mult"] = out["cost_mult"].astype(float)
    return out


@st.cache_data(show_spinner=False)
def t_stats() -> pd.DataFrame:
    """t-stats of mean daily return per strategy x split x cost (results/stats/t_stats.csv,
    made read-only from saved equity curves by `python -m scripts.t_stats`)."""
    return pd.read_csv(RESULTS / "stats" / "t_stats.csv")


@st.cache_data(show_spinner=False)
def phase5_json(name: str) -> dict:
    """results/phase5/<name>.json, e.g. 'classification_metrics' or 'random_filter_summary'."""
    return json.loads((RESULTS / "phase5" / f"{name}.json").read_text())


@st.cache_data(show_spinner=False)
def phase5_csv(name: str) -> pd.DataFrame:
    """results/phase5/<name>.csv, e.g. 'screener', 'shap_importance', 'random_filter_runs'."""
    return pd.read_csv(RESULTS / "phase5" / f"{name}.csv")


def figure_path(relative: str) -> Path | None:
    """Absolute path of a saved image (relative to the repo root), or None if missing."""
    p = REPO_ROOT / relative
    return p if p.exists() else None
