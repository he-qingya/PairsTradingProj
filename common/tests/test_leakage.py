"""Phase VII leakage review (team plan B1 Step 4), as tests that run on every `pytest`.

Each test checks one way the future could sneak into a past decision. They read only saved,
frozen files and never run the test-year backtest again. Plain-English write-up:
docs/LEAKAGE_REVIEW.md.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from common.config import REPO_ROOT, load_config
from common.data import load_close, load_open, load_vix, load_windows
from common.spread import fit_spread, pair_zscore
from common.backtester import _fit_from_row

RESULTS = REPO_ROOT / "results"
CFG = load_config()


@pytest.fixture(scope="module")
def close():
    return load_close()


@pytest.fixture(scope="module")
def open_():
    return load_open()


@pytest.fixture(scope="module")
def windows():
    return load_windows()


@pytest.fixture(scope="module")
def pairs():
    return pd.read_csv(RESULTS / "pairs" / "selected_pairs.csv")


def _saved_trade_files():
    files = sorted((RESULTS / "baselines").glob("*_1x/trades.parquet"))
    files += sorted((RESULTS / "phase5").glob("*_1x/trades.parquet"))
    files.append(RESULTS / "phase4" / "validation_trades.parquet")
    return [f for f in files if f.exists()]


# 1. Windows: we always learn on the past and trade the future.
def test_formation_ends_before_trading_starts(windows):
    assert (windows.formation_end < windows.trading_start).all()
    w = windows.sort_values("trading_start")
    assert (w.trading_end.iloc[:-1].to_numpy() < w.trading_start.iloc[1:].to_numpy()).all()


def test_splits_follow_the_calendar(windows):
    for split, (start, end) in CFG["windows"]["splits"].items():
        s = windows[windows.split == split]
        assert (s.trading_start >= pd.Timestamp(start)).all() and (s.trading_start <= pd.Timestamp(end)).all()
    test_start = pd.Timestamp(CFG["windows"]["splits"]["test"][0])
    assert (windows[windows.split != "test"].trading_end < test_start).all()


# 2. Pair statistics come from the formation window only.
def test_pair_fits_use_formation_prices_only(close, windows, pairs):
    w = windows.set_index("window_id")
    sample = pairs[pairs.method != "distance"].groupby("method").sample(60, random_state=7)
    for row in sample.itertuples():
        win = w.loc[row.window_id]
        form = close.loc[win.formation_start:win.formation_end]
        fit = fit_spread(form[row.etf1], form[row.etf2])
        assert fit.alpha == pytest.approx(row.alpha, abs=1e-8)
        assert fit.beta == pytest.approx(row.beta, abs=1e-8)
        assert fit.spread_std == pytest.approx(row.spread_std, abs=1e-8)


def test_pca_and_clusters_use_formation_prices_only():
    src = (REPO_ROOT / "analyst1" / "select_pairs.py").read_text()
    assert "close.loc[w.formation_start:w.formation_end]" in src
    assert "trading_end" not in src  # pair selection never slices trading-window prices


# 3. Signal on day t's close, trade on day t+1's open, for every saved trade.
@pytest.mark.parametrize("path", _saved_trade_files(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_trades_fill_at_next_open(path, close, open_):
    t = pd.read_parquet(path)
    if t.empty:
        return
    days = close.index
    nxt = pd.Series(days[1:], index=days[:-1])
    assert (t.entry_date.to_numpy() == nxt.loc[t.signal_date].to_numpy()).all()
    p1 = [open_.at[d, e] for d, e in zip(t.entry_date, t.etf1)]
    assert np.allclose(t.entry_price1, p1)
    normal = t[t.exit_reason != "window_end"]
    assert (normal.exit_date.to_numpy() == nxt.loc[normal.exit_signal_date].to_numpy()).all()
    assert np.allclose(normal.exit_price1, [open_.at[d, e] for d, e in zip(normal.exit_date, normal.etf1)])
    end = t[t.exit_reason == "window_end"]
    assert np.allclose(end.exit_price1, [close.at[d, e] for d, e in zip(end.exit_date, end.etf1)])


def test_signal_z_uses_saved_formation_fit(close, pairs):
    t = pd.read_parquet(RESULTS / "baselines" / "ml_nofilter_val_1x" / "trades.parquet").head(40)
    keyed = pairs.set_index(["window_id", "method", "etf1", "etf2"])
    for tr in t.itertuples():
        row = keyed.loc[(tr.window_id, tr.method, tr.etf1, tr.etf2)]
        z = pair_zscore(close[tr.etf1], close[tr.etf2], _fit_from_row(row))
        assert z.loc[tr.signal_date] == pytest.approx(tr.signal_z, abs=1e-9)
        assert abs(tr.signal_z) > CFG["signals"]["entry_z"]


# 4. Model features only use data up to the signal date.
def test_features_ignore_future_prices(close, windows, pairs):
    from analyst2.opportunities import FEATURES, build_opportunities

    win = windows[windows.split == "train"].iloc[4:5]
    ml = pairs[(pairs.window_id == win.window_id.iloc[0]) & (pairs.method == "ml")]
    vix = load_vix()
    base = build_opportunities(ml, close, vix, windows=win, cfg=CFG)
    assert len(base) >= 5
    cut = base.signal_date.sort_values().iloc[len(base) // 2]
    # Scramble every price and VIX value AFTER the cut date.
    rng = np.random.default_rng(0)
    shocked = close.copy()
    after = shocked.index > cut
    shocked.loc[after] = shocked.loc[after] * rng.uniform(0.8, 1.2, size=shocked.loc[after].shape)
    vix2 = vix.copy()
    vix2.loc[vix2.date > cut, "vix_close"] *= 3
    redo = build_opportunities(ml, shocked, vix2, windows=win, cfg=CFG)
    before = base[base.signal_date <= cut].set_index("opp_id")[list(FEATURES)]
    again = redo.set_index("opp_id").reindex(before.index)[list(FEATURES)]
    pd.testing.assert_frame_equal(before, again)


# 5. Training examples whose outcome lands after the training cutoff were dropped (purging).
def test_training_set_was_purged():
    from analyst2.opportunities import FEATURES

    opp = pd.read_parquet(RESULTS / "opportunities.parquet")
    ml = opp[(opp.method == "ml") & np.isfinite(opp[list(FEATURES)].to_numpy(float)).all(axis=1)]
    train_end = pd.Timestamp(CFG["windows"]["splits"]["train"][1])
    train = ml[ml.split == "train"]
    kept = train[train.exit_date <= train_end]
    summary = json.loads((RESULTS / "phase4" / "validation_summary.json").read_text())
    assert summary["n_train"] == len(kept)          # the model saw exactly the purged set
    # Every training outcome ends by the cutoff anyway: the last training window force-closes
    # on 31 Dec 2020, so the purge rule had nothing to remove (see docs/LEAKAGE_REVIEW.md).
    assert (train.exit_date <= train_end).all()
    assert (opp.split != "test").all()              # Phase IV never built test opportunities


# 6. The frozen model is the one the final test used, and it was chosen on validation only.
def test_final_test_used_the_frozen_model():
    manifest = json.loads((RESULTS / "phase5" / "manifest.json").read_text())
    digest = hashlib.sha256((REPO_ROOT / "models" / "trade_filter.joblib").read_bytes()).hexdigest()
    assert manifest["frozen_model_sha256"] == digest
    assert manifest["one_campaign"] is True
    threshold = json.loads((REPO_ROOT / "models" / "threshold.json").read_text())
    assert float(manifest["threshold"]) == float(threshold.get("threshold", threshold.get("value")))
    sweep = pd.read_csv(RESULTS / "phase4" / "threshold_sweep.csv")
    assert "test" not in " ".join(sweep.columns).lower()
