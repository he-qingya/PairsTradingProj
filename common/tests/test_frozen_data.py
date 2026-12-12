"""Checks the frozen Phase I files match the agreed formats (A5, A6)."""
import pandas as pd
import pytest

from common.config import load_config, processed_dir
from common.data import load_close, load_open, load_universe, load_vix, load_windows

pytestmark = pytest.mark.skipif(not (processed_dir() / "close.parquet").exists(),
                                reason="frozen data not present")


def test_prices_shape_and_range():
    close, opn = load_close(), load_open()
    cfg = load_config()
    assert close.shape == opn.shape
    assert close.index.equals(opn.index)
    assert close.index.is_monotonic_increasing and close.index.is_unique
    assert close.index[0] >= pd.Timestamp(cfg["data"]["start_date"])
    assert close.index[-1] == pd.Timestamp(cfg["data"]["end_date"])
    assert 80 <= close.shape[1] <= 100
    assert (close.stack() > 0).all() and (opn.stack() > 0).all()
    assert (close.isna() == opn.isna()).all().all()


def test_universe_matches_prices():
    u = load_universe()
    assert list(u.columns) == ["ticker", "group", "inception_date"]
    assert set(u.group) <= {"sector", "country", "bond", "commodity", "broad"}
    assert set(u.ticker) == set(load_close().columns)
    assert u.ticker.is_unique


def test_vix_format():
    v = load_vix()
    assert list(v.columns) == ["date", "vix_close"]
    assert v.vix_close.notna().all() and (v.vix_close > 0).all()
    assert set(load_close().index) <= set(v.date)  # every market day has a VIX value


def test_windows_file():
    w = load_windows()
    assert list(w.columns) == ["window_id", "formation_start", "formation_end",
                               "trading_start", "trading_end", "split"]
    days = set(load_close().index)
    for col in ["formation_start", "formation_end", "trading_start", "trading_end"]:
        assert set(w[col]) <= days  # every boundary is a real market day


def test_data_version_file():
    text = (processed_dir() / "DATA_VERSION.txt").read_text()
    for key in ["downloaded_utc", "yfinance_version", "trading_days", "tickers"]:
        assert key in text
