"""Export the frozen results as small JSON files for the Next.js website (web/).

Read-only over data/ and results/: it never downloads, trains or changes a saved file. It only
writes into web/public/data/. Rerun it whenever a saved result changes:

    python -m scripts.export_web_data

The website reads these files directly, so most pages load instantly without the Python API.
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from analyst1 import app_figures as fig
from common import data as common_data
from common.config import REPO_ROOT, load_config

RESULTS = REPO_ROOT / "results"
OUT = REPO_ROOT / "web" / "public" / "data"

STRATEGIES = {
    "ml_filtered": "ML pairs + trade filter",
    "ml_nofilter": "ML pairs, no filter",
    "coint": "Cointegration only",
    "distance": "Distance (textbook)",
    "cash": "Cash",
}
SPLITS = {"train": "Train 2012-2020", "val": "Validation 2021-2023", "test": "Final test 2024-2026"}
CLUSTERERS = ["optics", "dbscan", "kmeans"]


# ---------------------------------------------------------------- helpers

def _clean(x):
    """JSON-safe values: NaN -> None, numpy -> python, timestamps -> ISO dates."""
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        return None if math.isnan(v) or math.isinf(v) else v
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, pd.Timestamp):
        return x.strftime("%Y-%m-%d")
    return x


def _r(x, digits=6):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return round(float(x), digits)


def write(name: str, obj) -> None:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_clean(obj), separators=(",", ":")))


def records(df: pd.DataFrame, digits: int = 6) -> list[dict]:
    out = []
    for row in df.to_dict("records"):
        out.append({k: (_r(v, digits) if isinstance(v, (float, np.floating)) else v) for k, v in row.items()})
    return out


# ---------------------------------------------------------------- loaders (same rules as app/lib/data.py)

def result_dir(strategy: str, split: str, cost_mult: int) -> Path | None:
    if split == "test":
        d = RESULTS / "phase5" / f"{strategy}_{cost_mult}x"
        return d if d.exists() else None
    if strategy == "ml_filtered":
        return RESULTS / "phase4" if (split == "val" and cost_mult == 1) else None
    d = RESULTS / "baselines" / f"{strategy}_{split}_{cost_mult}x"
    return d if d.exists() else None


def load_run(strategy: str, split: str, cost_mult: int, kind: str) -> pd.DataFrame | None:
    d = result_dir(strategy, split, cost_mult)
    if d is None:
        return None
    f = d / (f"validation_{kind}.parquet" if d.name == "phase4" else f"{kind}.parquet")
    return pd.read_parquet(f) if f.exists() else None


def scoreboard() -> pd.DataFrame:
    cols = ["strategy", "split", "cost_mult", "total_return", "annual_return", "sharpe",
            "max_drawdown", "n_trades", "win_rate", "avg_holding_days"]
    rows = [pd.read_csv(RESULTS / "baselines" / "summary.csv")[cols]]
    m = json.loads((RESULTS / "phase4" / "validation_summary.json").read_text())["validation_filtered"]
    rows.append(pd.DataFrame([{"strategy": "ml_filtered", "split": "val", "cost_mult": 1.0,
                               **{k: m.get(k) for k in cols[3:]}}]))
    rows.append(pd.read_csv(RESULTS / "phase5" / "strategy_summary.csv").assign(split="test")[cols])
    out = pd.concat(rows, ignore_index=True)
    out["cost_mult"] = out["cost_mult"].astype(float)
    t = pd.read_csv(RESULTS / "stats" / "t_stats.csv")[["strategy", "split", "cost_mult", "t_newey_west",
                                                         "p_newey_west"]]
    return out.merge(t, on=["strategy", "split", "cost_mult"], how="left")


# ---------------------------------------------------------------- exports

def export_meta(cfg, close, uni, windows):
    ts = pd.read_csv(RESULTS / "pairs" / "tests_summary.csv")
    write("meta.json", {
        "config": {k: cfg[k] for k in ("sizing", "signals", "limits", "costs", "windows", "pair_screening", "label")},
        "strategies": STRATEGIES,
        "splits": SPLITS,
        "first_day": close.index.min(), "last_day": close.index.max(),
        "n_days": len(close), "n_etfs": int(uni.ticker.nunique()),
        "universe": records(uni[["ticker", "group"]]),
        "windows": [{"window_id": w.window_id, "split": w.split,
                     "formation_start": w.formation_start, "formation_end": w.formation_end,
                     "trading_start": w.trading_start, "trading_end": w.trading_end} for w in windows.itertuples()],
        "tests_summary": records(ts),
    })


def export_scoreboard():
    write("scoreboard.json", records(scoreboard()))


def export_equity():
    for strategy in STRATEGIES:
        for split in SPLITS:
            for cost in (1, 2, 4):
                eq = load_run(strategy, split, cost, "equity")
                if eq is None:
                    continue
                if "date" in eq.columns:
                    eq = eq.set_index("date")
                write(f"equity/{strategy}_{split}_{cost}x.json", {
                    "dates": [d.strftime("%Y-%m-%d") for d in pd.to_datetime(eq.index)],
                    "equity": [round(float(v), 2) for v in eq["equity"]],
                    "window": eq["window_id"].tolist() if "window_id" in eq else None,
                })


TRADE_COLS = ["window_id", "etf1", "etf2", "direction", "signal_date", "signal_z", "prob", "entry_date",
              "exit_signal_date", "exit_date", "exit_reason", "exit_z", "holding_days", "gross_pnl",
              "transaction_costs", "borrow_costs", "net_pnl"]


def export_trades():
    for strategy in STRATEGIES:
        if strategy == "cash":
            continue
        for split in SPLITS:
            t = load_run(strategy, split, 1, "trades")
            if t is None:
                continue
            t = t[[c for c in TRADE_COLS if c in t.columns]].copy()
            for c in ("signal_date", "entry_date", "exit_signal_date", "exit_date"):
                t[c] = pd.to_datetime(t[c]).dt.strftime("%Y-%m-%d")
            write(f"trades/{strategy}_{split}.json", records(t.sort_values("entry_date"), 4))


def export_prices(close):
    dates = [d.strftime("%Y-%m-%d") for d in close.index]
    write("prices/dates.json", dates)
    for t in close.columns:
        s = close[t]
        write(f"prices/{t}.json", [None if (isinstance(v, float) and math.isnan(v)) else float(f"{v:.7g}") for v in s])


def export_pairs(pairs):
    for wid, part in pairs.groupby("window_id"):
        write(f"pairs/{wid}.json", records(part.drop(columns=["window_id"]), 8))


def export_universe(close, uni, windows, clusters, pairs):
    ts = pd.read_csv(RESULTS / "pairs" / "tests_summary.csv")
    for w in windows.itertuples():
        base = fig.pca_map_data(close, w, clusters, uni, "optics")
        out = {"window_id": w.window_id, "explained_variance": base.attrs.get("explained_variance", []),
               "points": records(base[["ticker", "group", "pc1", "pc2"]], 4), "clusters": {}, "tables": {}}
        for c in CLUSTERERS:
            m = fig.pca_map_data(close, w, clusters, uni, c)
            out["clusters"][c] = dict(zip(m.ticker, m.cluster_id.astype(int)))
            out["tables"][c] = records(fig.cluster_table(m, pairs, w.window_id))
        out["tests"] = records(ts[ts.window_id == w.window_id])
        write(f"universe/{w.window_id}.json", out)

        # Correlation matrix (one order per clusterer, matrix stored once in optics order).
        corr = fig.correlation_matrix(close, w, clusters, "optics")
        orders = {c: list(fig.correlation_matrix(close, w, clusters, c).index) for c in CLUSTERERS}
        write(f"corr/{w.window_id}.json", {"tickers": list(corr.index),
                                            "matrix": [[round(float(v), 3) for v in row] for row in corr.to_numpy()],
                                            "orders": orders})


def export_final():
    p5, p4 = RESULTS / "phase5", RESULTS / "phase4"
    rj = lambda p: json.loads(p.read_text())  # noqa: E731
    by_year = {s: records(pd.read_csv(p5 / f"{s}_by_year.csv")) for s in STRATEGIES}
    by_group = {s: records(pd.read_csv(p5 / f"{s}_by_group.csv")) for s in STRATEGIES}
    write("final.json", {
        "classification": rj(p5 / "classification_metrics.json"),
        "random_test": rj(p5 / "random_filter_summary.json"),
        "random_val": rj(p4 / "random_filter_summary.json"),
        "random_runs_test": [round(float(x), 6) for x in pd.read_csv(p5 / "random_filter_runs.csv").total_return],
        "random_runs_val": [round(float(x), 6) for x in pd.read_csv(p4 / "random_filter_runs.csv").total_return],
        "shap_test": records(pd.read_csv(p5 / "shap_importance.csv")),
        "shap_val": records(pd.read_csv(p4 / "shap_importance.csv")),
        "model_comparison": records(pd.read_csv(p4 / "model_comparison.csv")),
        "threshold_sweep": records(pd.read_csv(p4 / "threshold_sweep.csv")),
        "validation": rj(p4 / "validation_summary.json"),
        "by_year": by_year,
        "by_group": by_group,
        "classification_by_year_group": records(pd.read_csv(p5 / "classification_by_year_group.csv")),
    })


def export_screener():
    s = pd.read_csv(RESULTS / "phase5" / "screener.csv")
    write("screener.json", records(s.drop(columns=[c for c in ("frozen_snapshot",) if c in s]), 4))


def export_hero(close, windows, pairs):
    """One real pair for the home page's animated chart: W21 USMV / XLRE (ML pairs, no filter, validation),
    five trades, all closed by convergence. It illustrates the mechanic; it is not the headline result."""
    wid, a, b = "W21", "USMV", "XLRE"
    w = windows[windows.window_id == wid].iloc[0]
    p = pairs[(pairs.window_id == wid) & (pairs.method == "ml") & (pairs.etf1 == a) & (pairs.etf2 == b)].iloc[0]
    s = fig.pair_series(close, p, w)
    s = s.set_index("date").loc[w.trading_start:w.trading_end]
    t = load_run("ml_nofilter", "val", 1, "trades")
    t = t[(t.window_id == wid) & (t.etf1 == a) & (t.etf2 == b)]
    write("hero.json", {
        "window_id": wid, "etf1": a, "etf2": b,
        "dates": [d.strftime("%Y-%m-%d") for d in s.index],
        "z": [round(float(v), 3) for v in s["z"]],
        "trades": [{"entry": e.strftime("%Y-%m-%d"), "exit": x.strftime("%Y-%m-%d"), "signal": sd.strftime("%Y-%m-%d"),
                    "exit_signal": xs.strftime("%Y-%m-%d"), "reason": r, "pnl": round(float(n), 2)}
                   for e, x, sd, xs, r, n in zip(t.entry_date, t.exit_date, t.signal_date, t.exit_signal_date,
                                                 t.exit_reason, t.net_pnl)],
    })


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    cfg = load_config()
    close, uni, windows = common_data.load_close(), common_data.load_universe(), common_data.load_windows()
    clusters = pd.read_csv(RESULTS / "pairs" / "clusters.csv")
    pairs = pd.read_csv(RESULTS / "pairs" / "selected_pairs.csv")
    export_meta(cfg, close, uni, windows)
    export_scoreboard()
    export_equity()
    export_trades()
    export_final()
    export_screener()
    export_pairs(pairs)
    export_prices(close)
    export_universe(close, uni, windows, clusters, pairs)
    export_hero(close, windows, pairs)
    total = sum(f.stat().st_size for f in OUT.rglob("*.json"))
    print(f"Wrote {sum(1 for _ in OUT.rglob('*.json'))} files, {total / 1e6:.1f} MB, to {OUT}")


if __name__ == "__main__":
    main()
