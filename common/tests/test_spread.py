"""Checks the shared spread maths against answers we know by hand."""
import math

import numpy as np
import pandas as pd
import pytest

from common.spread import (compute_spread, count_mean_crossings, engle_granger_pvalue,
                           fit_spread, half_life, pair_zscore, zscore)


def _dates(n):
    return pd.bdate_range("2020-01-01", periods=n)


def test_fit_recovers_known_alpha_and_beta():
    # ln(P1) = 0.3 + 1.5 * ln(P2) + small noise
    rng = np.random.default_rng(0)
    x = np.cumsum(rng.normal(0, 0.01, 500)) + np.log(50)
    noise = rng.normal(0, 0.002, 500)
    p2 = pd.Series(np.exp(x), index=_dates(500))
    p1 = pd.Series(np.exp(0.3 + 1.5 * x + noise), index=_dates(500))
    fit = fit_spread(p1, p2)
    assert fit.beta == pytest.approx(1.5, abs=0.01)
    assert fit.alpha == pytest.approx(0.3, abs=0.05)
    assert fit.spread_mean == pytest.approx(0.0, abs=1e-10)  # OLS residuals average zero
    assert fit.spread_std == pytest.approx(0.002, rel=0.1)
    assert fit.n_obs == 500


def test_zscore_matches_doc_example():
    # Team plan: spread 0.05, mean 0, sigma 0.02 gives z = 2.5
    z = zscore(pd.Series([0.05]), 0.0, 0.02)
    assert z.iloc[0] == pytest.approx(2.5)


def test_zscore_uses_frozen_fit_on_new_dates():
    p2 = pd.Series([100.0, 110.0], index=_dates(2))
    p1 = pd.Series([200.0, 220.0], index=_dates(2))
    from common.spread import SpreadFit
    fit = SpreadFit(alpha=math.log(2), beta=1.0, spread_mean=0.0, spread_std=0.02, n_obs=250)
    spread = compute_spread(p1, p2, fit)
    assert spread.abs().max() < 1e-12  # P1 is exactly 2x P2, so no gap
    p1_rich = p1 * math.exp(0.04)        # ETF1 about 4% rich
    z = pair_zscore(p1_rich, p2, fit)
    assert z.iloc[0] == pytest.approx(2.0)


def test_missing_days_are_skipped_in_fit():
    rng = np.random.default_rng(1)
    x = np.cumsum(rng.normal(0, 0.01, 200)) + 4
    p2 = pd.Series(np.exp(x), index=_dates(200))
    p1 = pd.Series(np.exp(1 + x + rng.normal(0, 0.003, 200)), index=_dates(200))
    p1.iloc[:50] = np.nan  # ETF1 not launched yet
    assert fit_spread(p1, p2).n_obs == 150


def test_half_life_of_known_ar1():
    # Gap keeps 0.9 of itself each day: half-life = ln(0.5)/ln(0.9), about 6.58 days
    rng = np.random.default_rng(2)
    s = [0.0]
    for _ in range(20000):
        s.append(0.9 * s[-1] + rng.normal(0, 0.01))
    hl = half_life(pd.Series(s))
    assert hl == pytest.approx(math.log(0.5) / math.log(0.9), rel=0.05)


def test_half_life_is_infinite_for_trending_series():
    assert half_life(pd.Series(np.arange(100, dtype=float) ** 1.5)) == float("inf")


def test_mean_crossings():
    assert count_mean_crossings(pd.Series([1, -1, 1, -1, 1]), mean=0) == 4
    assert count_mean_crossings(pd.Series([1, 0, -1]), mean=0) == 1  # touching 0 is not two crossings


def test_engle_granger_separates_tied_and_unrelated_pairs():
    # Seed 5 is fixed on purpose: with some seeds two unrelated random walks pass
    # the 5% bar by luck, which is exactly the multiple-testing risk in B2 Step 4.
    rng = np.random.default_rng(5)
    n = 252
    x = np.cumsum(rng.normal(0, 0.01, n)) + 4
    tied = 0.5 + x + rng.normal(0, 0.005, n)
    unrelated = np.cumsum(rng.normal(0, 0.01, n)) + 4
    p2 = pd.Series(np.exp(x), index=_dates(n))
    assert engle_granger_pvalue(pd.Series(np.exp(tied), index=_dates(n)), p2) < 0.05
    assert engle_granger_pvalue(pd.Series(np.exp(unrelated), index=_dates(n)), p2) > 0.05
