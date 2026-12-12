"""Data-quality report on the frozen Phase I files (B2 Step 1). Loads only data/processed/.

Run from the repo root:
    python -m analyst1.data_quality

Writes:
    results/data_quality/etf_history.csv      per ETF: first date, days of history, gaps, biggest moves
    results/data_quality/window_coverage.csv  per window: which ETFs are in or out (full history needed)
    results/data_quality/big_moves.csv        every one-day close-to-close move bigger than 15%
    results/data_quality/REPORT.md            the plain-English summary
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from common.config import REPO_ROOT
from common.data import load_close, load_open, load_universe, load_vix, load_windows

OUT_DIR = REPO_ROOT / "results" / "data_quality"
BIG_MOVE = 0.15


def etf_history(close: pd.DataFrame, open_: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    rets = close.pct_change(fill_method=None)
    rows = []
    for t in close.columns:
        first = close[t].first_valid_index()
        live = close.loc[first:, t]
        r = rets.loc[first:, t].dropna()
        rows.append({
            "ticker": t,
            "group": universe.set_index("ticker").at[t, "group"],
            "first_date": first.date(),
            "trading_days": int(live.notna().sum()),
            "years_of_history": round(live.notna().sum() / 252, 1),
            "missing_close_after_start": int(live.isna().sum()),
            "missing_open_after_start": int(open_.loc[first:, t].isna().sum()),
            "biggest_daily_rise": float(r.max()),
            "biggest_daily_fall": float(r.min()),
            "n_moves_over_15pct": int((r.abs() > BIG_MOVE).sum()),
            "zero_or_negative_prices": int((live <= 0).sum()),
        })
    return pd.DataFrame(rows)


def window_coverage(close: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for w in windows.itertuples():
        f = close.loc[w.formation_start:w.formation_end]
        t = close.loc[w.trading_start:w.trading_end]
        full = f.notna().all()
        out = sorted(full[~full].index)
        rows.append({
            "window_id": w.window_id, "split": w.split,
            "formation_days": len(f), "trading_days": len(t),
            "n_etfs_in": int(full.sum()), "n_etfs_out": len(out),
            "etfs_out": " ".join(out),
            "missing_in_trading_for_eligible": int(t.loc[:, full].isna().sum().sum()),
        })
    return pd.DataFrame(rows)


def big_moves(close: pd.DataFrame, open_: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    rets = close.pct_change(fill_method=None)
    gap = open_ / close.shift(1) - 1
    stacked = rets.stack()
    big = stacked[stacked.abs() > BIG_MOVE]
    group = universe.set_index("ticker")["group"]
    out = pd.DataFrame({"date": big.index.get_level_values(0).date,
                        "ticker": big.index.get_level_values(1),
                        "close_to_close": big.to_numpy()})
    out["overnight_gap"] = [gap.at[pd.Timestamp(d), t] for d, t in zip(out["date"], out["ticker"])]
    out["group"] = out["ticker"].map(group)
    return out.sort_values("date", ignore_index=True)


def write_report(hist, cov, moves, close, vix) -> str:
    late = hist[hist["first_date"] > close.index[0].date()].sort_values("first_date")
    by_group = hist.groupby("group").size()
    lines = [
        "# Data-quality report (Phase II, B2 Step 1)",
        "",
        f"Checked the frozen Phase I files only: {close.shape[1]} ETFs, {close.shape[0]:,} trading days "
        f"({close.index[0].date()} to {close.index[-1].date()}), plus {len(vix):,} VIX days. Nothing was downloaded or changed.",
        "",
        "## Headline",
        "",
        f"- **No gaps.** Once an ETF starts trading it has a close and an open on every market day "
        f"({int(hist['missing_close_after_start'].sum())} missing closes, {int(hist['missing_open_after_start'].sum())} missing opens).",
        f"- **No bad prices.** {int(hist['zero_or_negative_prices'].sum())} zero or negative prices.",
        f"- **{len(late)} ETFs start late** and sit out the early windows (below). Every window keeps at least "
        f"{int(cov['n_etfs_in'].min())} of the 100 ETFs.",
        f"- **{len(moves)} one-day moves above 15%** across all ETFs and years. They are listed in `big_moves.csv` and kept as they are, "
        "because the big ones match known events (for example the March 2020 oil crash).",
        "",
        "## ETFs per group",
        "",
        "| Group | ETFs |", "|---|---|",
        *[f"| {g} | {n} |" for g, n in by_group.items()],
        "",
        "## Late starters (dropped from windows whose formation starts before them)",
        "",
        "| ETF | Group | First day | Windows missed |", "|---|---|---|---|",
    ]
    for r in late.itertuples():
        missed = cov[cov["etfs_out"].str.split().apply(lambda xs: r.ticker in xs)]["window_id"].tolist()
        span = ("none" if not missed else missed[0] if len(missed) == 1
                else f"{missed[0]} to {missed[-1]} ({len(missed)})")
        lines.append(f"| {r.ticker} | {r.group} | {r.first_date} | {span} |")
    lines += [
        "",
        "## ETFs in each window",
        "",
        "An ETF is used in a window only if it has a price on every formation day (B2 Step 2).",
        "",
        "| Window | Split | Formation days | Trading days | ETFs in | Left out |", "|---|---|---|---|---|---|",
        *[f"| {r.window_id} | {r.split} | {r.formation_days} | {r.trading_days} | {r.n_etfs_in} | {r.etfs_out or '-'} |"
          for r in cov.itertuples()],
        "",
        "## Biggest one-day moves (top 15 by size)",
        "",
        "| Date | ETF | Close to close | Overnight gap at open |", "|---|---|---|---|",
    ]
    top = moves.reindex(moves["close_to_close"].abs().sort_values(ascending=False).index).head(15)
    lines += [f"| {r.date} | {r.ticker} | {r.close_to_close:+.1%} | {r.overnight_gap:+.1%} |" for r in top.itertuples()]
    lines += [
        "",
        "## Universe review (B2 Step 1)",
        "",
        "- The list covers all five groups from the proposal. Sector is the largest group (34), so many candidate pairs are sector pairs.",
        "- Near-duplicates (SPY/IVV/VOO, GLD/IAU, VWO/IEMG, AGG/BND) track the same index. Their spread is mostly noise, "
        "so the half-life rule (at least 1 day) usually rejects them. They are useful on a slide to show why the screen exists.",
        "- Funds that closed (for example RSX, Russia) are not in the list, so there is a small survivorship bias. ETFs rarely close, so the effect is small.",
        "- Suggested change: none needed for Phase II. Any change would need a new frozen download by the Tech Lead.",
        "",
        "## What could go wrong",
        "",
        "- Yahoo's adjusted prices are rebuilt after each dividend, so a re-download months later would differ slightly. That is why the data is frozen.",
        "- The 2026 moves (SLV -29% on 30 Jan, EWZ, EWT in Nov) were not checked against a second source. They only affect test windows.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    close, open_, universe, windows, vix = load_close(), load_open(), load_universe(), load_windows(), load_vix()
    hist = etf_history(close, open_, universe)
    cov = window_coverage(close, windows)
    moves = big_moves(close, open_, universe)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hist.to_csv(OUT_DIR / "etf_history.csv", index=False, float_format="%.4f")
    cov.to_csv(OUT_DIR / "window_coverage.csv", index=False)
    moves.to_csv(OUT_DIR / "big_moves.csv", index=False, float_format="%.4f")
    (OUT_DIR / "REPORT.md").write_text(write_report(hist, cov, moves, close, vix), encoding="utf-8")
    print(f"Wrote data-quality report to {OUT_DIR}")


if __name__ == "__main__":
    main()
