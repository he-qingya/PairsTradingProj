"""Rolling formation / trading windows (team plan, Rule 7).

12 months of formation, then 6 months of trading, rolled forward 6 months.
The first formation window is 2011 and the first trading window is Jan-Jun 2012.
Each window is labelled train / val / test by the year its trading window starts.

Every boundary is snapped to a real trading day taken from the frozen price data,
so formation_end and trading_start are always consecutive market days.

Run from the repo root to rebuild data/processed/windows.csv:
    python -m common.windows
"""
from __future__ import annotations

import pandas as pd

from common.config import load_config, processed_dir

COLUMNS = ["window_id", "formation_start", "formation_end",
           "trading_start", "trading_end", "split"]


def split_for_date(day, cfg: dict | None = None) -> str:
    """Return 'train', 'val' or 'test' for a date, using config.yaml's split ranges.
    A trade belongs to the period of the day it signalled (Rule 7)."""
    cfg = cfg or load_config()
    day = pd.Timestamp(day)
    for name, (start, end) in cfg["windows"]["splits"].items():
        if pd.Timestamp(start) <= day <= pd.Timestamp(end):
            return name
    raise ValueError(f"{day.date()} is outside every split")


def split_cutoff(split: str, cfg: dict | None = None) -> pd.Timestamp:
    """Last calendar day of a split. Training examples whose outcome (exit date)
    falls after split_cutoff('train') must be dropped (purging, Rule 7)."""
    cfg = cfg or load_config()
    return pd.Timestamp(cfg["windows"]["splits"][split][1])


def build_windows(trading_days: pd.DatetimeIndex, cfg: dict | None = None) -> pd.DataFrame:
    """Build the window table from a list of market days (e.g. the close.parquet index)."""
    cfg = cfg or load_config()
    w = cfg["windows"]
    days = pd.DatetimeIndex(trading_days).sort_values()
    form_len = pd.DateOffset(months=w["formation_months"])
    trade_len = pd.DateOffset(months=w["trading_months"])
    step = pd.DateOffset(months=w["step_months"])
    last_end = pd.Timestamp(w["last_trading_end"])

    rows = []
    form_start = pd.Timestamp(w["first_formation_start"])
    n = 0
    while form_start + form_len <= last_end:
        trade_start = form_start + form_len
        trade_stop = min(trade_start + trade_len, last_end + pd.Timedelta(days=1))  # exclusive
        f_days = days[(days >= form_start) & (days < trade_start)]
        t_days = days[(days >= trade_start) & (days < trade_stop)]
        if len(f_days) == 0 or len(t_days) == 0:
            break
        n += 1
        rows.append({
            "window_id": f"W{n:02d}",
            "formation_start": f_days[0].date(),
            "formation_end": f_days[-1].date(),
            "trading_start": t_days[0].date(),
            "trading_end": t_days[-1].date(),
            "split": split_for_date(t_days[0], cfg),
        })
        form_start = form_start + step
    return pd.DataFrame(rows, columns=COLUMNS)


def main() -> None:
    close = pd.read_parquet(processed_dir() / "close.parquet")
    windows = build_windows(close.index)
    out = processed_dir() / "windows.csv"
    windows.to_csv(out, index=False)
    print(windows.to_string(index=False))
    print(f"\nSaved {len(windows)} windows to {out}")


if __name__ == "__main__":
    main()
