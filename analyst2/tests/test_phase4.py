"""Checks for the real Phase IV handoff, without running a final-test window."""
from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd
import pytest

from analyst2.audit_dataset import audit_opportunities
from analyst2.opportunities import FEATURES, build_opportunities
from common.config import load_config
from common.data import load_close, load_universe, load_vix, load_windows


ROOT = Path(__file__).resolve().parents[2]


def test_saved_labels_match_shared_baseline_lifecycle():
    opportunities = pd.read_parquet(ROOT / "results" / "opportunities.parquet").set_index("opp_id")
    for split in ("train", "val"):
        trades = pd.read_parquet(ROOT / "results" / "baselines" /
                                 f"ml_nofilter_{split}_1x" / "trades.parquet")
        matched = trades.join(opportunities[["label", "exit_reason", "exit_date"]],
                              on="opp_id", rsuffix="_opportunity")
        assert matched.label.notna().all()
        assert matched.exit_reason.eq(matched.exit_reason_opportunity).all()
        assert matched.exit_date.eq(matched.exit_date_opportunity).all()
        assert matched.label.eq(matched.exit_reason.eq("converge").astype(int)).all()


def test_signal_features_do_not_change_when_future_prices_change():
    windows = load_windows()
    first_window = windows.iloc[0]
    selected = pd.read_csv(ROOT / "results" / "pairs" / "selected_pairs.csv")
    selected = selected[(selected.window_id == first_window.window_id) & (selected.method == "ml")].iloc[[0]]
    close = load_close().loc[:first_window.trading_end]
    vix = load_vix().loc[lambda f: f.date.le(first_window.trading_end)]
    original = build_opportunities(selected, close, vix, windows, load_config())
    assert not original.empty
    signal = original.iloc[0]

    changed_close = close.copy()
    future = changed_close.index > signal.signal_date
    changed_close.loc[future, [signal.etf1, signal.etf2, "SPY"]] *= 1.05
    changed_vix = vix.copy()
    changed_vix.loc[changed_vix.date.gt(signal.signal_date), "vix_close"] *= 1.5
    changed = build_opportunities(selected, changed_close, changed_vix, windows, load_config())
    same_signal = changed.set_index("opp_id").loc[signal.opp_id]
    pd.testing.assert_series_equal(signal[list(FEATURES)], same_signal[list(FEATURES)],
                                   check_names=False)


def test_audit_rejects_duplicate_opportunity_ids():
    opportunities = pd.read_parquet(ROOT / "results" / "opportunities.parquet")
    repeated = pd.concat([opportunities.iloc[[0]], opportunities.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate_opp_ids"):
        audit_opportunities(repeated, load_universe(), load_config())


def test_saved_model_and_probabilities_roundtrip():
    model = joblib.load(ROOT / "models" / "trade_filter.joblib")
    saved_features = json.loads((ROOT / "models" / "features.json").read_text())["features"]
    assert saved_features == list(FEATURES)
    opportunities = pd.read_parquet(ROOT / "results" / "opportunities.parquet")
    sample = opportunities[opportunities.method.eq("ml")].iloc[:10]
    expected = model.predict_proba(sample[saved_features].astype(float))[:, 1]
    saved = pd.read_parquet(ROOT / "results" / "predictions.parquet").set_index("opp_id")
    np.testing.assert_allclose(expected, saved.loc[sample.opp_id, "prob"].to_numpy())
