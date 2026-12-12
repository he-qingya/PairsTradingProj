"""Checks the rolling windows follow Rule 7."""
import pandas as pd

from common.windows import build_windows, split_cutoff, split_for_date


def _windows():
    days = pd.bdate_range("2011-01-03", "2026-12-04")
    return build_windows(days)


def test_first_window_matches_the_plan():
    w = _windows().iloc[0]
    assert str(w.formation_start) == "2011-01-03"
    assert str(w.formation_end) == "2011-12-30"
    assert str(w.trading_start) == "2012-01-02"   # business days here; real data uses market days
    assert w.split == "train"


def test_window_count_and_splits():
    w = _windows()
    assert len(w) == 30
    assert w.split.value_counts().to_dict() == {"train": 18, "val": 6, "test": 6}
    assert str(w.iloc[-1].trading_end) == "2026-12-04"


def test_trading_follows_formation_with_no_overlap():
    w = _windows()
    for r in w.itertuples():
        assert pd.Timestamp(r.formation_end) < pd.Timestamp(r.trading_start)
    # Trading windows are back to back, never overlapping
    ends = pd.to_datetime(w.trading_end).iloc[:-1].to_numpy()
    starts = pd.to_datetime(w.trading_start).iloc[1:].to_numpy()
    assert (ends < starts).all()


def test_split_helpers():
    assert split_for_date("2020-12-31") == "train"
    assert split_for_date("2021-01-04") == "val"
    assert split_for_date("2024-01-02") == "test"
    assert split_cutoff("train") == pd.Timestamp("2020-12-31")
