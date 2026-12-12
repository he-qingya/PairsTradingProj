"""Phase III: run the baseline strategies through the shared backtester (B1 Step 4).

Run from the repo root (after python -m analyst1.select_pairs):
    python -m scripts.run_baselines

Strategies: cash, distance, coint (cointegration-only) and ml_nofilter (the PCA + OPTICS pairs
traded on every signal, with no trade filter yet). Each runs on the train and validation
windows separately, at 1x, 2x and 4x costs. Test windows are NOT run: the final test happens
once, after Lincoln freezes the config (Rule 7).

Writes results/baselines/<strategy>_<split>_<k>x/{trades.parquet, equity.parquet, metrics.json},
results/baselines/summary.csv and results/baselines/equity_curves.png.
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from common.backtester import run_backtest
from common.config import REPO_ROOT, load_config
from common.data import load_close, load_open, load_windows

OUT = REPO_ROOT / "results" / "baselines"
PAIRS = REPO_ROOT / "results" / "pairs" / "selected_pairs.csv"
STRATEGIES = {"cash": None, "distance": "distance", "coint": "coint", "ml_nofilter": "ml"}
SPLITS = ("train", "val")
LABELS = {"cash": "Cash (do nothing)", "distance": "Distance (top 20 SSD)",
          "coint": "Cointegration only", "ml_nofilter": "PCA + OPTICS pairs, no filter yet"}


def _clean(obj):
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, float) and obj != obj:
        return None
    return obj


def main() -> None:
    cfg = load_config()
    close, open_, windows = load_close(), load_open(), load_windows()
    pairs = pd.read_csv(PAIRS)
    rows, curves = [], {}
    for name, method in STRATEGIES.items():
        p = pairs[pairs["method"] == method] if method else pairs.iloc[0:0]
        for split in SPLITS:
            for k in cfg["costs"]["stress_multipliers"]:
                trades, equity, m = run_backtest(p, close, open_, cfg, cost_mult=k,
                                                 windows=windows, splits=(split,))
                exp = OUT / f"{name}_{split}_{k:g}x"
                exp.mkdir(parents=True, exist_ok=True)
                trades.to_parquet(exp / "trades.parquet", index=False)
                equity.to_parquet(exp / "equity.parquet")
                (exp / "metrics.json").write_text(json.dumps(_clean(m), indent=2, default=str))
                rows.append({"strategy": name, "split": split, "cost_mult": k,
                             **{key: m[key] for key in ["total_return", "annual_return", "annual_volatility",
                                                        "sharpe", "max_drawdown", "n_trades", "win_rate",
                                                        "avg_holding_days", "avg_net_pnl_per_trade",
                                                        "total_transaction_costs", "total_borrow_costs",
                                                        "corr_with_spy", "went_bust"]},
                             **{f"exits_{r}": m["exit_reasons"].get(r, 0)
                                for r in ["converge", "stop", "timeout", "window_end"]}})
                if k == 1.0:
                    curves[(name, split)] = equity["equity"]
                print(f"{name:12s} {split:5s} {k:g}x  Sharpe {m['sharpe']:+.2f}  "
                      f"return {m['total_return']:+.1%}  trades {m['n_trades']}")
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "summary.csv", index=False, float_format="%.4f")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), sharey=False)
    colours = {"cash": "#888888", "distance": "#d95f02", "coint": "#7570b3", "ml_nofilter": "#1b9e77"}
    for ax, split in zip(axes, SPLITS):
        for name in STRATEGIES:
            s = curves[(name, split)]
            ax.plot(s.index, s.values, label=LABELS[name], color=colours[name], lw=1.6)
        ax.set_title(f"{'Training' if split == 'train' else 'Validation'} windows, 1x costs")
        ax.set_ylabel("Account value (USD)")
        ax.grid(alpha=0.3)
        loc = mdates.AutoDateLocator()
        ax.xaxis.set_major_locator(loc)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(loc))
    axes[0].legend(loc="lower left", fontsize=8, framealpha=0.9)
    fig.suptitle("Baseline strategies, $10,000 start, equal-dollar legs (test period not run)")
    fig.tight_layout()
    fig.savefig(OUT / "equity_curves.png", dpi=150)
    print(f"\nWrote {OUT / 'summary.csv'} and equity_curves.png")


if __name__ == "__main__":
    main()
