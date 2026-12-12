"""ONE-TIME data download (team plan A5). Tech Lead only.

Downloads yfinance adjusted open and close prices for the ETF universe and the
VIX, then freezes them in data/processed/. Nobody else runs this: everyone loads
the frozen files through common/data.py.

    python scripts/download_data.py            # refuses if frozen data already exists
    python scripts/download_data.py --force    # re-download: bump DATA_VERSION and tell the team

Outputs (A6):
    data/processed/close.parquet, open.parquet   rows = dates, columns = tickers
    data/processed/vix.parquet                   date, vix_close
    data/processed/universe.csv                  ticker, group, inception_date
    data/processed/windows.csv                   built by common/windows.py
    data/processed/DATA_VERSION.txt              download date, versions, row counts, checksums
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.config import REPO_ROOT, load_config, processed_dir  # noqa: E402
from common.windows import build_windows  # noqa: E402

SOURCE_LIST = REPO_ROOT / "data" / "universe_source.csv"
DATA_VERSION = "1"


def _download(tickers: list[str], start: str, end_exclusive: str) -> pd.DataFrame:
    for attempt in range(4):
        try:
            df = yf.download(tickers, start=start, end=end_exclusive, auto_adjust=True,
                             group_by="column", progress=False, threads=True)
            if not df.empty:
                return df
        except Exception as exc:  # network hiccup: wait and retry
            print(f"  download attempt {attempt + 1} failed: {exc}")
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Download failed for {tickers[:5]}...")


def _field(df: pd.DataFrame, field: str, tickers: list[str]) -> pd.DataFrame:
    out = df[field]
    if isinstance(out, pd.Series):
        out = out.to_frame(tickers[0])
    return out.reindex(columns=tickers)


def _inception_date(ticker: str) -> pd.Timestamp | None:
    """First trading day according to Yahoo's metadata."""
    try:
        t = yf.Ticker(ticker)
        t.history(period="5d", auto_adjust=True)
        ms = t.history_metadata.get("firstTradeDate")
        if ms:
            return pd.Timestamp(ms, unit="s").normalize()
    except Exception as exc:
        print(f"  no inception metadata for {ticker}: {exc}")
    return None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--force", action="store_true", help="overwrite frozen data")
    args = parser.parse_args()

    cfg = load_config()
    out_dir = processed_dir(cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    if (out_dir / "close.parquet").exists() and not args.force:
        sys.exit("Frozen data already exists. Use --force only if the Tech Lead decided to re-download.")

    start = cfg["data"]["start_date"]
    end = cfg["data"]["end_date"]
    end_exclusive = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    source = pd.read_csv(SOURCE_LIST)
    tickers = source["ticker"].tolist()

    print(f"Downloading {len(tickers)} ETFs, {start} to {end} (auto_adjust=True)...")
    raw = _download(tickers, start, end_exclusive)
    close = _field(raw, "Close", tickers)
    opn = _field(raw, "Open", tickers)

    # Retry any ticker that came back empty, one at a time.
    for t in [t for t in tickers if close[t].isna().all()]:
        print(f"  retrying {t} on its own")
        one = _download([t], start, end_exclusive)
        close[t] = _field(one, "Close", [t])[t]
        opn[t] = _field(one, "Open", [t])[t]
    still_empty = [t for t in tickers if close[t].isna().all()]
    if still_empty:
        raise RuntimeError(f"No data for: {still_empty}")

    # Keep US market days only (days SPY traded); missing data stays blank (A6).
    market_days = close["SPY"].dropna().index
    close = close.loc[market_days].sort_index()
    opn = opn.loc[market_days].sort_index()
    close.index = pd.DatetimeIndex(close.index.date, name="date")
    opn.index = pd.DatetimeIndex(opn.index.date, name="date")
    close.columns.name = None
    opn.columns.name = None

    print("Downloading VIX...")
    vix_raw = _download(["^VIX"], start, end_exclusive)
    vix = _field(vix_raw, "Close", ["^VIX"])["^VIX"].dropna()
    vix = pd.DataFrame({"date": pd.DatetimeIndex(vix.index.date), "vix_close": vix.to_numpy()})

    print("Looking up inception dates...")
    inception = {}
    for t in tickers:
        meta = _inception_date(t)
        first_seen = close[t].first_valid_index()
        # Metadata can be missing; fall back to the first day we have data.
        inception[t] = (meta or first_seen).date()
    universe = source[["ticker", "group"]].copy()
    universe["inception_date"] = universe["ticker"].map(inception)

    close.to_parquet(out_dir / "close.parquet")
    opn.to_parquet(out_dir / "open.parquet")
    vix.to_parquet(out_dir / "vix.parquet", index=False)
    universe.to_csv(out_dir / "universe.csv", index=False)
    windows = build_windows(close.index, cfg)
    windows.to_csv(out_dir / "windows.csv", index=False)

    # Record what was frozen.
    first_valid = close.apply(lambda s: s.first_valid_index())
    late_starters = first_valid[first_valid > close.index[0]].sort_values()
    gaps = {t: int(close.loc[first_valid[t]:, t].isna().sum()) for t in tickers}
    gaps = {t: n for t, n in gaps.items() if n}
    lines = [
        f"DATA_VERSION: {DATA_VERSION}",
        f"downloaded_utc: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}",
        f"yfinance_version: {yf.__version__}",
        f"pandas_version: {pd.__version__}",
        "price_adjustment: auto_adjust=True (open and close)",
        f"requested_range: {start} to {end}",
        f"actual_range: {close.index[0].date()} to {close.index[-1].date()}",
        f"trading_days: {len(close)}",
        f"tickers: {close.shape[1]}",
        f"close_rows: {len(close)}  open_rows: {len(opn)}  vix_rows: {len(vix)}",
        f"close_nonblank_cells: {int(close.notna().sum().sum())}",
        f"open_nonblank_cells: {int(opn.notna().sum().sum())}",
        f"windows: {len(windows)} ({', '.join(f'{k}={v}' for k, v in windows['split'].value_counts().items())})",
        "",
        "ETFs whose data starts after the first day (blank before then):",
        *[f"  {t}: {d.date()}" for t, d in late_starters.items()],
        "",
        "Blank days after an ETF's first price (should be 0 or tiny):",
        *([f"  {t}: {n}" for t, n in gaps.items()] or ["  none"]),
        "",
        "sha256 (first 16 hex chars):",
        *[f"  {p.name}: {_sha256(p)}" for p in sorted(out_dir.glob("*.parquet"))],
        *[f"  {p.name}: {_sha256(p)}" for p in sorted(out_dir.glob("*.csv"))],
    ]
    (out_dir / "DATA_VERSION.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
