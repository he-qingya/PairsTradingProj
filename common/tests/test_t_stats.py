"""Checks for scripts/t_stats.py (read-only t-statistics over saved equity curves)."""
import math

import numpy as np
import pandas as pd

from scripts.t_stats import build_table, t_stats


def test_simple_t_matches_textbook_formula():
    r = pd.Series(np.random.default_rng(1).normal(0.001, 0.01, 500))
    out = t_stats(r)
    assert math.isclose(out["t_simple"], r.mean() / (r.std(ddof=1) / math.sqrt(len(r))), rel_tol=1e-12)
    assert 0 <= out["p_newey_west"] <= 1


def test_saved_table_matches_a_fresh_build():
    saved = pd.read_csv("results/stats/t_stats.csv")
    fresh = build_table()
    pd.testing.assert_frame_equal(saved.reset_index(drop=True), fresh.reset_index(drop=True),
                                  check_dtype=False, atol=1e-10)


def test_t_equals_sharpe_times_root_years():
    saved = pd.read_csv("results/stats/t_stats.csv")
    test = pd.read_csv("results/phase5/strategy_summary.csv")
    row = saved[(saved.strategy == "ml_filtered") & (saved.split == "test") & (saved.cost_mult == 1)].iloc[0]
    sharpe = test[(test.strategy == "ml_filtered") & (test.cost_mult == 1)].sharpe.iloc[0]
    assert math.isclose(row.t_simple, sharpe * math.sqrt(row.n_days / 252), rel_tol=1e-6)
