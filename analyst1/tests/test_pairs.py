"""Checks for Phase II pair selection: the screen on made-up data, and the real output files."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from analyst1.clustering import same_cluster_pairs
from analyst1.screening import eligible_tickers, pair_stats, reject_reasons
from analyst1.select_pairs import CANDIDATE_COLUMNS, OUT_DIR, SELECTED_COLUMNS
from common.config import load_config
from common.data import load_close, load_windows
from common.spread import fit_spread


def _prices(n=252, seed=1):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2015-01-01", periods=n)
    common = np.cumsum(rng.normal(0, 0.01, n))
    gap = np.zeros(n)
    for i in range(1, n):                       # a gap that halves in about 5 days
        gap[i] = 0.87 * gap[i - 1] + rng.normal(0, 0.004)
    other = np.cumsum(rng.normal(0, 0.01, n))   # an unrelated random walk
    return pd.DataFrame({"A": 50 * np.exp(common + gap), "B": 80 * np.exp(common),
                         "C": 30 * np.exp(other)}, index=dates)


def test_linked_pair_passes_and_unlinked_pair_fails():
    px = _prices()
    good = pd.DataFrame([pair_stats("W", px, "A", "B")])
    bad = pd.DataFrame([pair_stats("W", px, "A", "C")])
    assert reject_reasons(good).iloc[0] == ""
    assert 1 <= good["half_life"].iloc[0] <= 60
    assert "coint p" in reject_reasons(bad).iloc[0]


def test_negative_beta_pair_is_rejected():
    px = _prices()
    good = pd.DataFrame([pair_stats("W", px, "A", "B")])
    flipped = good.assign(beta=-good["beta"])
    assert reject_reasons(good).iloc[0] == ""
    assert "beta not positive" in reject_reasons(flipped).iloc[0]


def test_eligible_needs_full_history():
    px = _prices()
    px.iloc[:10, 2] = np.nan
    assert eligible_tickers(px) == ["A", "B"]


def test_same_cluster_pairs_skips_noise():
    labels = pd.Series({"XLE": 0, "XOP": 0, "OIH": 0, "GLD": 1, "IAU": 1, "SPY": -1, "IVV": -1})
    assert same_cluster_pairs(labels) == {("OIH", "XLE"), ("OIH", "XOP"), ("XLE", "XOP"), ("GLD", "IAU")}


# ---- the real files written by python -m analyst1.select_pairs ----
needs_outputs = pytest.mark.skipif(not (OUT_DIR / "selected_pairs.csv").exists(),
                                   reason="run python -m analyst1.select_pairs first")


@pytest.fixture(scope="module")
def selected():
    return pd.read_csv(OUT_DIR / "selected_pairs.csv")


@needs_outputs
def test_selected_pairs_format(selected):
    assert list(selected.columns) == SELECTED_COLUMNS
    assert set(selected["method"]) == {"ml", "distance", "coint"}
    assert set(selected["window_id"]) == set(load_windows()["window_id"])
    assert (selected["etf1"] < selected["etf2"]).all()
    assert not selected.duplicated(["window_id", "method", "etf1", "etf2"]).any()


@needs_outputs
def test_methods_follow_their_rules(selected):
    cfg = load_config()["pair_screening"]
    screened = selected[selected["method"].isin(["ml", "coint"])]
    assert (screened["coint_pvalue"] < cfg["coint_pvalue_max"]).all()
    assert screened["half_life"].between(cfg["half_life_min_days"], cfg["half_life_max_days"]).all()
    assert (screened["n_crossings"] >= cfg["min_mean_crossings"]).all()
    assert (selected[selected["method"] == "distance"].groupby("window_id").size() == cfg["distance_top_n"]).all()
    assert selected.loc[selected["method"] == "ml", "cluster_id"].notna().all()
    # every ml pair also passes coint-only (same tests, fewer candidates)
    key = ["window_id", "etf1", "etf2"]
    ml = selected[selected["method"] == "ml"][key]
    co = selected[selected["method"] == "coint"][key]
    assert len(ml.merge(co, on=key)) == len(ml)


@needs_outputs
def test_fits_use_formation_window_only(selected):
    close, windows = load_close(), load_windows().set_index("window_id")
    for _, row in selected.sample(15, random_state=0).iterrows():
        w = windows.loc[row["window_id"]]
        f = close.loc[w.formation_start:w.formation_end]
        fit = fit_spread(f[row["etf1"]], f[row["etf2"]])
        assert row["beta"] == pytest.approx(fit.beta, rel=1e-6)
        assert row["spread_std"] == pytest.approx(fit.spread_std, rel=1e-6)


@needs_outputs
def test_candidates_file():
    cand = pd.read_csv(OUT_DIR / "candidates_all.csv.gz")
    assert list(cand.columns) == CANDIDATE_COLUMNS
    rejected = cand[~cand["selected"]]
    assert (rejected["reject_reason"].fillna("") != "").all()
