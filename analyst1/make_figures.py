"""Slide-ready method figures for Phase VI, made only from saved files.

    python -m analyst1.make_figures

Writes:
    docs/figures/phase6_pca_variance.png         how much daily movement the 5 PCA themes explain, per window
    docs/figures/phase6_clusterer_comparison.png OPTICS vs DBSCAN vs k-means (from cluster_comparison.csv)
    docs/figures/phase6_example_pair.png         one training-window pair's z-score with its trades

Matplotlib is used (not Plotly) because saving Plotly figures as PNG needs an extra package
that is not in requirements.txt. Nothing here downloads data or writes into data/ or results/.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from analyst1 import app_figures as af  # noqa: E402
from common.config import REPO_ROOT, load_config  # noqa: E402
from common.data import load_close, load_windows  # noqa: E402

FIG_DIR = REPO_ROOT / "docs" / "figures"
PAIRS = REPO_ROOT / "results" / "pairs"
SPLIT_COLOURS = {"train": "#8fb3ee", "val": "#e07b39", "test": "#7f8c8d"}
SPLIT_NAMES = {"train": "Train (2012-2020)", "val": "Validation (2021-2023)", "test": "Test (2024-2026)"}
CLUSTERER_NAMES = {"optics": "OPTICS (ours)", "dbscan": "DBSCAN", "kmeans": "k-means (k=10)"}
CLUSTERER_COLOURS = {"optics": "#2a6fdb", "dbscan": "#8fb3ee", "kmeans": "#c8c8c8"}

# The example pair: a training window (never validation or test), with a converge, a stop and a timeout.
EXAMPLE = {"window_id": "W14", "etf1": "EWH", "etf2": "MCHI", "split": "train"}


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def pca_variance_figure(comparison: pd.DataFrame, path):
    """Bar per window: share of daily movement the PCA themes explain, coloured by split."""
    d = comparison[comparison.clusterer == "optics"].sort_values("window_id")
    fig, ax = plt.subplots(figsize=(11, 4.2), dpi=160)
    ax.bar(d.window_id, d.pca_variance_explained * 100, color=[SPLIT_COLOURS[s] for s in d.split])
    mean = d.pca_variance_explained.mean() * 100
    ax.axhline(mean, color="#333333", linestyle="--", linewidth=1)
    ax.text(-0.4, mean + 2, f"average {mean:.0f}%", ha="left", fontsize=9,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    ax.set_ylim(0, 105)
    ax.set_ylabel("% of daily movement explained")
    ax.set_title("5 hidden themes (PCA) explain most of how our ETFs move, in every formation window",
                 fontsize=11, loc="left")
    ax.tick_params(axis="x", labelrotation=90, labelsize=8)
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in SPLIT_COLOURS.values()]
    ax.legend(handles, SPLIT_NAMES.values(), frameon=False, fontsize=8, loc="upper center", ncol=3,
              bbox_to_anchor=(0.5, -0.18))
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def clusterer_comparison_figure(comparison: pd.DataFrame, path):
    """Four small panels: averages over all 30 windows for each clusterer."""
    avg = comparison.groupby("clusterer").mean(numeric_only=True).reindex(list(CLUSTERER_NAMES))
    panels = [
        ("n_candidate_pairs", "Pairs tested per window", "{:.0f}"),
        ("n_pairs_passing_screen", "Pairs kept per window", "{:.0f}"),
        ("pass_rate", "Share that pass the screen", "{:.1%}"),
        ("silhouette", "Group tightness (silhouette)", "{:.2f}"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.8), dpi=160)
    names = [CLUSTERER_NAMES[c] for c in avg.index]
    colours = [CLUSTERER_COLOURS[c] for c in avg.index]
    for ax, (col, title, fmt) in zip(axes, panels):
        vals = avg[col].to_numpy()
        bars = ax.bar(names, vals, color=colours)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.tick_params(axis="x", labelsize=8, labelrotation=20)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        _style(ax)
    fig.suptitle("OPTICS runs the fewest tests and finds the tightest groups; pass rates are similar for all three",
                 fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def example_pair_figure(close, windows, pairs, trades, cfg, path, example=EXAMPLE):
    """One pair's z-score over its formation and trading windows, with the rule lines and its trades."""
    w = windows[windows.window_id == example["window_id"]].iloc[0]
    p = pairs[(pairs.window_id == w.window_id) & (pairs.method == "ml")
              & (pairs.etf1 == example["etf1"]) & (pairs.etf2 == example["etf2"])].iloc[0]
    s = af.pair_series(close, p, w)
    t = af.pair_trades(trades, w.window_id, p.etf1, p.etf2)
    sig = cfg["signals"]

    fig, ax = plt.subplots(figsize=(11.5, 4.8), dpi=160)
    ax.axvspan(w.formation_start, w.formation_end, color="#999999", alpha=0.12, lw=0)
    ax.plot(s.date, s.z, color="#333333", linewidth=1)
    for level, colour, style, label in [(sig["entry_z"], "#2a6fdb", "--", "entry"),
                                        (sig["exit_z"], "#2ca02c", ":", "exit (converged)"),
                                        (sig["stop_z"], "#d62728", "--", "stop-loss")]:
        for sign in (1, -1):
            ax.axhline(sign * level, color=colour, linestyle=style, linewidth=1)
        ax.text(1.005, level, f"{label} ±{level:g}", transform=ax.get_yaxis_transform(), va="center",
                fontsize=8, color=colour)
    ex, ey, xx, xy = af.marker_points(s, t)
    ax.scatter(ex, ey, marker=">", s=70, color="#2a6fdb", zorder=3, label="bet triggered (fills next open)")
    for reason, colour in af.EXIT_COLOURS.items():
        idx = [i for i, r in enumerate(t.exit_reason) if r == reason]
        if idx:
            net = t.net_pnl.iloc[idx].sum()
            ax.scatter([xx[i] for i in idx], [xy[i] for i in idx], marker="X", s=70, color=colour, zorder=3,
                       label=f"exit: {reason} ({len(idx)}, net ${net:+.2f})")
    top = max(sig["stop_z"] + 0.8, float(s.z.abs().max()) + 0.3)
    ax.set_ylim(-top, top)
    ax.text(w.formation_start, top * 0.92, "  formation window: alpha, beta, mean and std fitted here",
            fontsize=8, color="#555555")
    ax.text(w.trading_start, top * 0.92, "  trading window: fit frozen, no future prices", fontsize=8,
            color="#555555")
    ax.set_ylabel("spread z-score")
    ax.legend(loc="lower left", fontsize=8, frameon=True, framealpha=0.9)
    ax.set_title(f"{p.etf1} / {p.etf2} ({w.window_id}, training years): bet when the gap passes "
                 f"±{sig['entry_z']:g}, exit at ±{sig['exit_z']:g}, stop at ±{sig['stop_z']:g}, "
                 f"or after {sig['max_hold_days']} days", fontsize=10.5, loc="left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    comparison = pd.read_csv(PAIRS / "cluster_comparison.csv")
    pairs = pd.read_csv(PAIRS / "selected_pairs.csv")
    split = EXAMPLE["split"]
    trades = pd.read_parquet(REPO_ROOT / "results" / "baselines" / f"ml_nofilter_{split}_1x" / "trades.parquet")
    outputs = {
        "phase6_pca_variance.png": lambda p: pca_variance_figure(comparison, p),
        "phase6_clusterer_comparison.png": lambda p: clusterer_comparison_figure(comparison, p),
        "phase6_example_pair.png": lambda p: example_pair_figure(load_close(), load_windows(), pairs, trades,
                                                                 load_config(), p),
    }
    for name, make in outputs.items():
        make(FIG_DIR / name)
        print("wrote", (FIG_DIR / name).relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
