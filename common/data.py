"""Load the frozen Phase I data. Nobody calls yfinance outside Phase I (A5).

    from common.data import load_close, load_open, load_vix, load_universe, load_windows
    close = load_close()          # rows = trading dates, columns = tickers
"""
from __future__ import annotations

import pandas as pd

from common.config import processed_dir


def load_close() -> pd.DataFrame:
    """Adjusted close prices. Missing data (e.g. before an ETF existed) is NaN."""
    return pd.read_parquet(processed_dir() / "close.parquet")


def load_open() -> pd.DataFrame:
    """Adjusted open prices, same shape and dates as load_close()."""
    return pd.read_parquet(processed_dir() / "open.parquet")


def load_vix() -> pd.DataFrame:
    """VIX closing level, columns: date, vix_close."""
    df = pd.read_parquet(processed_dir() / "vix.parquet")
    df["date"] = pd.to_datetime(df["date"])
    return df


def load_universe() -> pd.DataFrame:
    """ETF list, columns: ticker, group, inception_date."""
    return pd.read_csv(processed_dir() / "universe.csv", parse_dates=["inception_date"])


def load_windows() -> pd.DataFrame:
    """Rolling windows, columns: window_id, formation_start, formation_end,
    trading_start, trading_end, split."""
    date_cols = ["formation_start", "formation_end", "trading_start", "trading_end"]
    return pd.read_csv(processed_dir() / "windows.csv", parse_dates=date_cols)
