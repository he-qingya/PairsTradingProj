"""The one shared spread and z-score formula (team plan, Rule 1).

    ln(P1) = alpha + beta * ln(P2) + spread        (OLS, formation window only)
    z      = (spread - mean) / std                  (mean, std frozen from formation)

Everyone (pair screening, labels, backtester, app) imports these functions, so
every z-score in the project matches. Do not copy or rewrite this maths elsewhere.

Typical use:
    fit = fit_spread(close.loc[f0:f1, "XLE"], close.loc[f0:f1, "XOP"])
    z = pair_zscore(close.loc[t0:t1, "XLE"], close.loc[t0:t1, "XOP"], fit)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SpreadFit:
    """Everything learned from the formation window. Kept fixed during trading."""
    alpha: float        # intercept of the OLS line
    beta: float         # slope = hedge ratio
    spread_mean: float  # average formation spread (about 0 by construction)
    spread_std: float   # standard deviation of the formation spread (ddof=1)
    n_obs: int          # formation days used

    def to_dict(self) -> dict:
        return asdict(self)


def _aligned_logs(p1: pd.Series, p2: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Log prices on the days where both ETFs have a positive price."""
    both = pd.concat([p1, p2], axis=1).dropna()
    both = both[(both.iloc[:, 0] > 0) & (both.iloc[:, 1] > 0)]
    return np.log(both.iloc[:, 0]), np.log(both.iloc[:, 1])


def fit_spread(p1_formation: pd.Series, p2_formation: pd.Series) -> SpreadFit:
    """Fit ln(P1) = alpha + beta * ln(P2) by OLS on formation prices only.

    Pass raw adjusted prices (not logs). Days where either price is missing are skipped.
    """
    y, x = _aligned_logs(p1_formation, p2_formation)
    if len(y) < 30:
        raise ValueError(f"Only {len(y)} shared formation days; need at least 30.")
    design = np.column_stack([np.ones(len(x)), x.to_numpy()])
    (alpha, beta), *_ = np.linalg.lstsq(design, y.to_numpy(), rcond=None)
    resid = y.to_numpy() - alpha - beta * x.to_numpy()
    return SpreadFit(alpha=float(alpha), beta=float(beta),
                     spread_mean=float(resid.mean()),
                     spread_std=float(resid.std(ddof=1)),
                     n_obs=int(len(y)))


def compute_spread(p1: pd.Series, p2: pd.Series, fit: SpreadFit) -> pd.Series:
    """Spread on any dates using the frozen alpha and beta: ln(P1) - alpha - beta*ln(P2)."""
    spread = np.log(p1) - fit.alpha - fit.beta * np.log(p2)
    return spread.rename("spread")


def zscore(spread: pd.Series, mean: float, std: float) -> pd.Series:
    """z = (spread - mean) / std, using the frozen formation mean and std."""
    if not std > 0:
        raise ValueError("Spread standard deviation must be positive.")
    return ((spread - mean) / std).rename("z")


def pair_zscore(p1: pd.Series, p2: pd.Series, fit: SpreadFit) -> pd.Series:
    """Daily z-score for a pair, from prices and a formation fit."""
    return zscore(compute_spread(p1, p2, fit), fit.spread_mean, fit.spread_std)


def half_life(spread: pd.Series) -> float:
    """Days for a gap to close halfway back to its mean.

    Fits the AR(1) model  spread_t - spread_{t-1} = a + b * spread_{t-1}  by OLS,
    so each day the gap keeps (1 + b) of itself, and
        half-life = -ln(2) / ln(1 + b).
    Returns inf when the spread does not pull back (b >= 0).
    """
    s = pd.Series(spread).dropna()
    lag = s.shift(1).iloc[1:]
    delta = (s - s.shift(1)).iloc[1:]
    design = np.column_stack([np.ones(len(lag)), lag.to_numpy()])
    (_, b), *_ = np.linalg.lstsq(design, delta.to_numpy(), rcond=None)
    if b >= 0:
        return float("inf")
    if b <= -1:
        return 0.0
    return float(-np.log(2) / np.log(1 + b))


def count_mean_crossings(spread: pd.Series, mean: float | None = None) -> int:
    """How many times the spread crosses its mean (B2 Step 4 needs at least 12)."""
    s = pd.Series(spread).dropna()
    centre = s.mean() if mean is None else mean
    signs = np.sign(s.to_numpy() - centre)
    signs = signs[signs != 0]
    return int(np.count_nonzero(np.diff(signs)))


def engle_granger_pvalue(p1_formation: pd.Series, p2_formation: pd.Series) -> float:
    """Engle-Granger cointegration p-value on log prices, with ETF1 as the
    dependent side, matching fit_spread. Below 0.05 passes (B2 Step 4)."""
    from statsmodels.tsa.stattools import coint

    y, x = _aligned_logs(p1_formation, p2_formation)
    _, pvalue, _ = coint(y.to_numpy(), x.to_numpy(), trend="c")
    return float(pvalue)
