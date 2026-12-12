"""Every chart for the Phase VIII learning guide and slide deck.

Run from the repo root:  python -m scripts.presentation_figures
Writes PNGs to docs/figures/guide/. It only READS saved files (data/processed, results/, research/out, models/).
It never downloads data, never fits a trading model, and never reruns a backtest or the final test.
The one calculation it repeats is Phase II's PCA + OPTICS on a single formation window (W01) to draw the map,
using the same analyst1 functions and settings, so the map matches results/pairs/clusters.csv.
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Patch
from sklearn.metrics import roc_auc_score, roc_curve

from analyst1 import clustering
from common.config import REPO_ROOT, load_config
from common.data import load_close, load_universe, load_windows
from common.spread import SpreadFit, pair_zscore

OUT = REPO_ROOT / "docs" / "figures" / "guide"
RES = REPO_ROOT / "results"
RESEARCH = REPO_ROOT / "research" / "out"

# One colour per strategy, used in every chart: our strategy in the accent blue, our unfiltered pairs
# in a light tint of it, every baseline in grey.
COL = {
    "ml_filtered": "#1d4e89",  # our final strategy: the accent
    "ml_nofilter": "#9db4cf",  # same pairs, no filter: light blue
    "coint": "#7a7a7a",  # cointegration-only: dark grey
    "distance": "#c4c4c4",  # distance: light grey
    "cash": "#333333",  # cash: near black
    "random": "#a8a8a8",  # random filters: mid grey
}
NAME = {
    "ml_filtered": "ML filter (PCA+OPTICS pairs)",
    "ml_nofilter": "PCA+OPTICS pairs, no filter",
    "coint": "Cointegration only",
    "distance": "Distance (textbook)",
    "cash": "Cash",
}
SPLIT_COL = {"train": "#c4c4c4", "val": "#7f7f7f", "test": "#1d4e89"}
SPLIT_NAME = {"train": "Train 2012-20", "val": "Validation 2021-23", "test": "Test 2024-26"}
GOOD, BAD = "#2e7d5b", "#b03a2e"

plt.rcParams.update(
    {
        "figure.dpi": 100,
        "savefig.dpi": 200,
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "legend.frameon": False,
    }
)


def save(fig, name: str, source: str) -> None:
    fig.text(0.01, 0.005, f"Source: {source}", fontsize=7, color="#777777", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  {name}.png")


def pct(ax, axis="y"):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=None)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


# ---------------------------------------------------------------- overview


def pipeline() -> None:
    steps = [
        ("I. Data", "100 US ETFs, 2011-2026\nfrozen once, 30 windows"),
        ("II. Pairs", "PCA fingerprints\nOPTICS clusters\n4-rule cointegration screen"),
        ("III. Backtester", "z-score rules, $1,000 legs\nfees + borrow\nnext-day-open fills"),
        ("IV. ML filter", "label: converges?\nlogistic / XGBoost\nthreshold on validation"),
        ("V. Final test", "frozen, run once\n2024 to Dec 2026\nvs baselines + random"),
        ("Research", "diagnose the loss\n87 variants on train/val\ndeflated Sharpe"),
    ]
    fig, ax = plt.subplots(figsize=(13, 2.9))
    ax.set_axis_off()
    w, gap = 1.0, 0.28
    for i, (title, body) in enumerate(steps):
        x = i * (w + gap)
        colour = "#b03a2e" if title.startswith("V.") else ("#7f7f7f" if title == "Research" else "#1d4e89")
        ax.add_patch(FancyBboxPatch((x, 0), w, 1, boxstyle="round,pad=0.02,rounding_size=0.06", fc="white", ec=colour, lw=2))
        ax.text(x + w / 2, 0.8, title, ha="center", va="center", fontsize=11, fontweight="bold", color=colour)
        ax.text(x + w / 2, 0.38, body, ha="center", va="center", fontsize=8.5, color="#333333")
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + w + gap - 0.03, 0.5), xytext=(x + w + 0.03, 0.5), arrowprops=dict(arrowstyle="->", lw=1.5, color="#555555"))
    ax.text(0, -0.22, "Phases VI-VII: the Streamlit app, leakage review (7 automatic checks) and t-stats sit on top of these saved results.",
            fontsize=9, color="#555555")
    ax.set_xlim(-0.05, len(steps) * (w + gap) - gap + 0.05)
    ax.set_ylim(-0.3, 1.05)
    ax.set_title("The pipeline: every phase reads the saved output of the one before it", loc="left")
    save(fig, "00_pipeline", "project design (START_HERE.md)")


def headline() -> None:
    s = pd.read_csv(RES / "phase5" / "strategy_summary.csv")
    s = s[s.cost_mult == 1.0].set_index("strategy")
    rnd = json.loads((RES / "phase5" / "random_filter_summary.json").read_text())
    rows = [
        ("coint", s.loc["coint", "total_return"]),
        ("cash", 0.0),
        ("random", rnd["mean_return"]),
        ("ml_filtered", s.loc["ml_filtered", "total_return"]),
        ("distance", s.loc["distance", "total_return"]),
        ("ml_nofilter", s.loc["ml_nofilter", "total_return"]),
    ]
    labels = {**NAME, "random": "200 random filters (average)"}
    fig, ax = plt.subplots(figsize=(9, 4))
    y = np.arange(len(rows))[::-1]
    for yi, (k, v) in zip(y, rows):
        ax.barh(yi, v, color=COL[k], height=0.6)
        ax.text(v + (0.002 if v >= 0 else -0.002), yi, f"{v:+.2%}", va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.set_yticks(y, [labels[k] for k, _ in rows])
    ax.axvline(0, color="#333333", lw=1)
    pct(ax, "x")
    ax.set_xlim(-0.095, 0.035)
    ax.grid(axis="y", visible=False)
    ax.set_title("Final test, 2024 to 4 Dec 2026, 1x costs: nothing beats cash robustly")
    ax.set_xlabel("Total return on the $10,000 account")
    save(fig, "00_headline_final_test", "results/phase5/strategy_summary.csv, random_filter_summary.json")


# ---------------------------------------------------------------- phase I


def universe_and_windows() -> None:
    uni = load_universe()
    cov = pd.read_csv(RES / "data_quality" / "window_coverage.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 3.8), gridspec_kw={"width_ratios": [1, 1.6]})
    counts = uni.group.value_counts()
    bars = a.bar(counts.index, counts.values, color="#1d4e89")
    a.bar_label(bars, padding=2)
    a.set_title("100 ETFs in five groups")
    a.set_ylabel("Number of ETFs")
    a.grid(axis="x", visible=False)
    colours = [SPLIT_COL[s] for s in cov.split]
    b.bar(cov.window_id, cov.n_etfs_in, color=colours)
    b.set_ylim(90, 100.5)
    b.set_title("ETFs with a full formation year, per window (late starters sit out)")
    b.set_ylabel("ETFs used")
    b.tick_params(axis="x", rotation=90, labelsize=7)
    b.grid(axis="x", visible=False)
    b.legend(handles=[Patch(color=SPLIT_COL[s], label=SPLIT_NAME[s]) for s in ["train", "val", "test"]], loc="upper left", ncol=3, fontsize=8)
    save(fig, "01_universe", "data/processed/universe.csv, results/data_quality/window_coverage.csv")


def windows_timeline() -> None:
    w = load_windows()
    fig, ax = plt.subplots(figsize=(12, 5.2))
    for i, r in w.iterrows():
        y = len(w) - i
        ax.barh(y, (r.formation_end - r.formation_start).days, left=r.formation_start, color="#d9d9d9", height=0.7)
        ax.barh(y, (r.trading_end - r.trading_start).days, left=r.trading_start, color=SPLIT_COL[r.split], height=0.7)
    ax.set_yticks([len(w) - i for i in range(len(w))], w.window_id, fontsize=6.5)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    handles = [Patch(color="#d9d9d9", label="12-month formation (fit the pair)")]
    handles += [Patch(color=SPLIT_COL[s], label=f"6-month trading: {SPLIT_NAME[s]}") for s in ["train", "val", "test"]]
    ax.legend(handles=handles, loc="lower left", fontsize=8)
    ax.grid(axis="y", visible=False)
    ax.set_title("30 rolling windows: learn on 12 months, trade the next 6, roll forward 6")
    save(fig, "01_windows", "data/processed/windows.csv")


def price_vs_returns() -> None:
    close = load_close()
    p = close[["XLE", "XOP"]].loc["2011-01-03":"2012-06-29"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 3.8))
    (p / p.iloc[0] * 100).plot(ax=a, color=["#1d4e89", "#8c8c8c"])
    a.set_title("Prices wander (XLE vs XOP, rebased to 100)")
    a.set_xlabel("")
    r = p.pct_change().dropna()
    b.scatter(r.XLE, r.XOP, s=8, alpha=0.6, color="#1d4e89")
    b.set_title(f"Daily returns move together (correlation {r.corr().iloc[0, 1]:.2f})")
    b.set_xlabel("XLE daily return")
    b.set_ylabel("XOP daily return")
    pct(b)
    pct(b, "x")
    save(fig, "01_prices_vs_returns", "data/processed/close.parquet (W01 formation + trading)")


# ---------------------------------------------------------------- phase II


def pca_variance() -> None:
    cc = pd.read_csv(RES / "pairs" / "cluster_comparison.csv")
    cc = cc[cc.clusterer == "optics"]
    w = load_windows().set_index("window_id")
    close = load_close()
    r0 = w.loc["W01"]
    ret = clustering.formation_returns(close.loc[r0.formation_start:r0.formation_end])
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler

    ev = PCA(n_components=10).fit(StandardScaler().fit_transform(ret.to_numpy())).explained_variance_ratio_
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 3.8))
    a.bar(range(1, 11), ev, color=["#1d4e89"] * 5 + ["#c9d6e6"] * 5)
    a.plot(range(1, 11), np.cumsum(ev), color="#333333", marker="o", ms=3, label="cumulative")
    a.set_xticks(range(1, 11))
    a.set_xlabel("Principal component")
    a.set_title("W01: the first 5 'themes' explain most daily movement")
    a.legend()
    pct(a)
    b.bar(cc.window_id, cc.pca_variance_explained, color=[SPLIT_COL[s] for s in cc.split])
    b.axhline(cc.pca_variance_explained.mean(), color="#333333", ls="--", lw=1)
    b.text(0, cc.pca_variance_explained.mean() + 0.01, f"average {cc.pca_variance_explained.mean():.0%}", fontsize=8)
    b.set_ylim(0.5, 0.9)
    b.tick_params(axis="x", rotation=90, labelsize=7)
    b.set_title("Variance explained by 5 components, every window")
    pct(b)
    b.grid(axis="x", visible=False)
    save(fig, "02_pca_variance", "results/pairs/cluster_comparison.csv; W01 recomputed from close.parquet")


def cluster_map() -> None:
    w = load_windows().set_index("window_id").loc["W01"]
    close = load_close()
    uni = load_universe().set_index("ticker")
    ret = clustering.formation_returns(close.loc[w.formation_start:w.formation_end])
    fp, _ = clustering.pca_fingerprints(ret)
    saved = pd.read_csv(RES / "pairs" / "clusters.csv").query("window_id == 'W01' and clusterer == 'optics'").set_index("ticker").cluster_id
    lab = saved.reindex(fp.index)
    fig, (ax, zx) = plt.subplots(1, 2, figsize=(14, 6.5), gridspec_kw={"width_ratios": [1, 1.25]})
    noise = lab == -1
    cmap = plt.get_cmap("tab10")
    clusters = sorted(lab[~noise].unique())
    colour = {c: cmap(i % 10) for i, c in enumerate(clusters)}
    zoom = fp.PC1 > 0.15
    for a, sel in [(ax, fp.index == fp.index), (zx, zoom.values)]:
        a.scatter(fp.PC1[noise & sel], fp.PC2[noise & sel], s=25, color="#d0d0d0", label="no group (not paired)")
        for c in clusters:
            m = (lab == c) & sel
            a.scatter(fp.PC1[m], fp.PC2[m], s=50, color=colour[c], edgecolor="white", lw=0.5)
    for c in clusters:
        m = lab == c
        if (m & ~zoom).any():
            mm = m & ~zoom
            ax.annotate(", ".join(fp.index[mm]), (fp.PC1[mm].mean(), fp.PC2[mm].max()), fontsize=7.5, color=colour[c],
                        xytext=(0, 8), textcoords="offset points", ha="center", fontweight="bold")
    for t in fp.index[zoom]:
        c = lab[t]
        zx.annotate(t, (fp.PC1[t], fp.PC2[t]), fontsize=6.5, color="#999999" if c == -1 else colour[c], xytext=(3, 2), textcoords="offset points",
                    fontweight="normal" if c == -1 else "bold")
    x0, x1 = fp.PC1[zoom].min() - 0.03, fp.PC1[zoom].max() + 0.06
    y0, y1 = fp.PC2[zoom].min() - 0.05, fp.PC2[zoom].max() + 0.05
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ls="--", ec="#777777"))
    ax.text(x0, y1 + 0.05, "zoomed on the right", fontsize=7.5, color="#777777")
    ax.set_xlabel("PC1 loading (standardised)")
    ax.set_ylabel("PC2 loading (standardised)")
    ax.set_title(f"W01 (formation 2011): OPTICS finds {len(clusters)} groups; grey ETFs fit none")
    ax.legend(loc="lower left", fontsize=8)
    zx.set_title("Zoom: the stock ETFs, where groups sit close together")
    zx.set_xlabel("PC1 loading (standardised)")
    zx.text(0.01, 0.01, "Clusters use all 5 components; this 2-D view squashes 3 of them, so neighbours here can be in different groups.",
            transform=zx.transAxes, fontsize=7, color="#555555")
    save(fig, "02_cluster_map_W01", "close.parquet W01 formation; labels from results/pairs/clusters.csv")


def clusterer_comparison() -> None:
    cc = pd.read_csv(RES / "pairs" / "cluster_comparison.csv")
    m = cc.groupby("clusterer")[["n_candidate_pairs", "silhouette", "n_pairs_passing_screen", "pass_rate"]].mean()
    m = m.loc[["optics", "dbscan", "kmeans"]]
    names = ["OPTICS (main)", "DBSCAN", "k-means (k=10)"]
    cols = ["#1d4e89", "#9e9e9e", "#c6c6c6"]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, col, title, fmt in zip(
        axes,
        ["n_candidate_pairs", "silhouette", "pass_rate"],
        ["Candidate pairs to test per window (fewer = fewer flukes)", "Silhouette (higher = tighter groups)", "Share of candidates passing the screen"],
        ["{:.0f}", "{:.2f}", "{:.1%}"],
    ):
        bars = ax.bar(names, m[col], color=cols)
        ax.bar_label(bars, labels=[fmt.format(v) for v in m[col]], padding=2)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="x", labelsize=8)
    axes[1].set_ylim(0, 0.7)
    pct(axes[2])
    save(fig, "02_clusterer_comparison", "results/pairs/cluster_comparison.csv (average of 30 windows)")


def funnel_stages() -> list[tuple[str, float]]:
    """Average pairs per window left after each step of pair selection."""
    c = pd.read_csv(RES / "pairs" / "candidates_all.csv.gz")
    ts = pd.read_csv(RES / "pairs" / "tests_summary.csv")
    nwin = ts.window_id.nunique()
    all_pairs = ts[ts.method == "coint"].n_candidates.sum() / nwin
    ml = c[c.method == "ml"].copy()
    reason = ml.reject_reason.fillna("")
    p_ok = ~reason.str.contains("coint p")
    hl_ok = p_ok & ~reason.str.contains("half-life")
    cr_ok = hl_ok & ~reason.str.contains("crossings")
    beta_ok = cr_ok & ~reason.str.contains("beta")
    stages = [
        ("Every possible pair", all_pairs),
        ("Same OPTICS cluster", len(ml) / nwin),
        ("Cointegrated (p < 0.05)", p_ok.sum() / nwin),
        ("Half-life 1 to 60 days", hl_ok.sum() / nwin),
        ("At least 12 mean crossings", cr_ok.sum() / nwin),
        ("Beta positive = kept", beta_ok.sum() / nwin),
    ]
    return stages


def selection_funnel() -> None:
    stages = funnel_stages()
    all_pairs = stages[0][1]
    fig, ax = plt.subplots(figsize=(10, 4))
    y = np.arange(len(stages))[::-1]
    vals = [v for _, v in stages]
    ax.barh(y, vals, color=["#c6c6c6"] + ["#1d4e89"] * 5, height=0.65)
    ax.set_xscale("log")
    for yi, v in zip(y, vals):
        ax.text(v * 1.08, yi, f"{v:,.0f}", va="center", fontsize=9)
    ax.set_yticks(y, [s for s, _ in stages])
    ax.set_xlabel("Pairs per window (average of 30 windows, log scale)")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Pair selection funnel: about {all_pairs:,.0f} possible pairs become {vals[-1]:.0f} per window")
    save(fig, "02_selection_funnel", "results/pairs/candidates_all.csv.gz, tests_summary.csv")


def beta_distribution() -> None:
    c = pd.read_csv(RES / "pairs" / "candidates_all.csv.gz")
    reason = c.reject_reason.fillna("")
    passed_other = ~reason.str.contains("coint p|half-life|crossings")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    bins = np.linspace(-1.5, 2.5, 61)
    for m, label in [("coint", "Cointegration only"), ("ml", "PCA+OPTICS clusters")]:
        b = c[(c.method == m) & passed_other].beta
        neg = (b <= 0).mean()
        ax.hist(b, bins=bins, density=True, alpha=0.6, color=COL[m if m == "coint" else "ml_filtered"], label=f"{label}: {neg:.0%} negative")
    ax.axvline(0, color=BAD, lw=1.5)
    ax.text(0.02, ax.get_ylim()[1] * 0.9, "beta <= 0 now rejected", color=BAD, fontsize=9)
    ax.set_xlabel("Hedge ratio (beta) of pairs that passed the other three rules")
    ax.set_ylabel("Density")
    ax.set_title("Testing every pair lets through 'pairs' that move in opposite directions")
    ax.legend()
    save(fig, "02_beta_distribution", "results/pairs/candidates_all.csv.gz")


def example_pair() -> None:
    cfg = load_config()
    sig = cfg["signals"]
    close = load_close()
    w = load_windows().set_index("window_id").loc["W01"]
    row = pd.read_csv(RES / "pairs" / "selected_pairs.csv").query("window_id == 'W01' and method == 'ml' and etf1 == 'XLE' and etf2 == 'XOP'").iloc[0]
    fit = SpreadFit(alpha=row.alpha, beta=row.beta, spread_mean=row.spread_mean, spread_std=row.spread_std, n_obs=252)
    p = close[["XLE", "XOP"]].loc[w.formation_start:w.trading_end]
    z = pair_zscore(p.XLE, p.XOP, fit)
    tr = pd.read_parquet(RES / "baselines" / "ml_nofilter_train_1x" / "trades.parquet")
    tr = tr[(tr.window_id == "W01") & (tr.etf1 == "XLE") & (tr.etf2 == "XOP")]
    fig, (a, b) = plt.subplots(2, 1, figsize=(12, 6.5), sharex=True, gridspec_kw={"height_ratios": [1, 1.2]})
    (p / p.iloc[0] * 100).plot(ax=a, color=["#1d4e89", "#8c8c8c"])
    a.set_title(f"XLE / XOP, window W01: beta {row.beta:.2f}, half-life {row.half_life:.1f} days, p = {row.coint_pvalue:.3f}, {row.n_crossings} crossings")
    a.set_ylabel("Price, rebased to 100")
    for ax in (a, b):
        ax.axvspan(w.formation_start, w.formation_end, color="#eeeeee", zorder=0)
    a.text(w.formation_start, a.get_ylim()[1] * 0.98, " formation: fit alpha, beta, mean, std", va="top", fontsize=8, color="#555555")
    a.text(w.trading_start, a.get_ylim()[1] * 0.98, " trading: rules fixed, no refit", va="top", fontsize=8, color="#555555")
    b.plot(z.index, z, color="#333333", lw=1)
    for lvl, col, lab in [(sig["entry_z"], "#1d4e89", "entry"), (sig["exit_z"], GOOD, "exit"), (sig["stop_z"], BAD, "stop")]:
        for s in (1, -1):
            b.axhline(s * lvl, color=col, ls="--", lw=1)
        b.text(z.index[-1], lvl, f" {lab} {lvl:g}", color=col, va="center", fontsize=8)
    for _, t in tr.iterrows():
        b.scatter(t.entry_date, z.get(t.signal_date, np.nan), marker="^", color="#1d4e89", s=50, zorder=3)
        b.scatter(t.exit_date, t.exit_z, marker="o", color={"converge": GOOD, "stop": BAD}.get(t.exit_reason, "#999999"), s=40, zorder=3)
    b.set_ylabel("z-score of the spread")
    b.set_ylim(-5, 5)
    b.set_title(f"The z-score and its trades in the trading half ({len(tr)} trades: triangles = entry, dots = exit)")
    save(fig, "02_example_pair_XLE_XOP", "close.parquet, results/pairs/selected_pairs.csv, results/baselines/ml_nofilter_train_1x")


# ---------------------------------------------------------------- phase III


def annotated_trade() -> None:
    cfg = load_config()
    sig = cfg["signals"]
    close = load_close()
    pairs = pd.read_csv(RES / "pairs" / "selected_pairs.csv")
    tr = pd.read_parquet(RES / "baselines" / "ml_nofilter_train_1x" / "trades.parquet")
    conv = tr[(tr.exit_reason == "converge") & (tr.holding_days.between(5, 12))].sort_values("net_pnl", ascending=False)
    t = conv.iloc[len(conv) // 3]  # a typical, not the best, converging trade
    row = pairs.query("window_id == @t.window_id and method == 'ml' and etf1 == @t.etf1 and etf2 == @t.etf2").iloc[0]
    fit = SpreadFit(alpha=row.alpha, beta=row.beta, spread_mean=row.spread_mean, spread_std=row.spread_std, n_obs=252)
    lo = t.signal_date - pd.Timedelta(days=25)
    hi = t.exit_date + pd.Timedelta(days=15)
    p = close[[t.etf1, t.etf2]].loc[lo:hi]
    z = pair_zscore(p[t.etf1], p[t.etf2], fit)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(z.index, z, color="#333333", lw=1.4)
    for lvl, col, lab in [(sig["entry_z"], "#1d4e89", "entry |z| > 2"), (sig["exit_z"], GOOD, "converge |z| <= 0.5"), (sig["stop_z"], BAD, "stop |z| >= 3.5")]:
        for s in (1, -1):
            ax.axhline(s * lvl, color=col, ls="--", lw=1)
        ax.text(z.index[0], lvl + 0.1, lab, color=col, fontsize=8)
    zs = z.loc[t.signal_date]
    ax.annotate(f"Signal at close\nz = {zs:.2f}", (t.signal_date, zs), xytext=(-90, 25), textcoords="offset points",
                arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.annotate(f"Enter next open\n{'short' if t.direction < 0 else 'buy'} {t.etf1}, {'buy' if t.direction < 0 else 'short'} {t.etf2}\n$1,000 each side",
                (t.entry_date, z.loc[t.entry_date]), xytext=(15, 30), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.annotate(f"Gap closed: exit next open\nheld {t.holding_days} days\ngross \\${t.gross_pnl:.2f}, fees \\${t.transaction_costs + t.borrow_costs:.2f}\nnet \\${t.net_pnl:.2f}",
                (t.exit_date, t.exit_z), xytext=(20, -55), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontsize=8)
    ax.axvspan(t.entry_date, t.exit_date, color="#1d4e89", alpha=0.07)
    ax.set_ylim(-4.2, 4.2)
    ax.set_ylabel("z-score")
    ax.set_title(f"One real trade, step by step: {t.etf1} / {t.etf2}, window {t.window_id}")
    save(fig, "03_annotated_trade", "results/baselines/ml_nofilter_train_1x/trades.parquet, selected_pairs.csv")


def baseline_equity() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2), sharey=False)
    for ax, split in zip(axes, ["train", "val"]):
        for s in ["ml_nofilter", "coint", "distance", "cash"]:
            e = pd.read_parquet(RES / "baselines" / f"{s}_{split}_1x" / "equity.parquet").equity
            ax.plot(e.index, e / 1e4 - 1, color=COL[s], lw=1.8 if s == "ml_nofilter" else 1.2, label=f"{NAME[s]}: {e.iloc[-1] / 1e4 - 1:+.1%}")
        if split == "val":
            e = pd.read_parquet(RES / "phase4" / "validation_equity.parquet").equity
            ax.plot(e.index, e / 1e4 - 1, color=COL["ml_filtered"], lw=2, label=f"{NAME['ml_filtered']}: {e.iloc[-1] / 1e4 - 1:+.1%}")
        ax.set_title(SPLIT_NAME[split] + ", 1x costs")
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        pct(ax)
        ax.legend(fontsize=8, loc="lower left")
    axes[0].set_ylabel("Cumulative return")
    save(fig, "03_equity_train_val", "results/baselines/*_1x/equity.parquet, results/phase4/validation_equity.parquet")


def exit_mix() -> None:
    s = pd.read_csv(RES / "baselines" / "summary.csv")
    s = s[(s.cost_mult == 1) & (s.strategy != "cash")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.6), sharey=True)
    cols = {"exits_converge": GOOD, "exits_timeout": "#bdbdbd", "exits_stop": BAD, "exits_window_end": "#7f7f7f"}
    for ax, split in zip(axes, ["train", "val"]):
        d = s[s.split == split].set_index("strategy").loc[["ml_nofilter", "coint", "distance"]]
        share = d[list(cols)].div(d[list(cols)].sum(axis=1), axis=0)
        left = np.zeros(len(share))
        for c, colr in cols.items():
            ax.barh([NAME[k] for k in share.index], share[c], left=left, color=colr, label=c.replace("exits_", "").replace("_", " "))
            for i, v in enumerate(share[c]):
                if v > 0.06:
                    ax.text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=8, color="white")
            left += share[c].values
        ax.set_title(f"How trades end: {SPLIT_NAME[split]}")
        pct(ax, "x")
        ax.grid(visible=False)
    axes[1].legend(loc="lower center", bbox_to_anchor=(0.5, -0.35), ncol=4, fontsize=8)
    save(fig, "03_exit_reasons", "results/baselines/summary.csv")


def cost_stress_trainval() -> None:
    s = pd.read_csv(RES / "baselines" / "summary.csv")
    s = s[s.strategy != "cash"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharey=True)
    for ax, split in zip(axes, ["train", "val"]):
        d = s[s.split == split].pivot(index="strategy", columns="cost_mult", values="total_return").loc[["ml_nofilter", "coint", "distance"]]
        x = np.arange(3)
        for j, cm in enumerate([1, 2, 4]):
            vals = d[cm].clip(lower=-1.0)
            bars = ax.bar(x + (j - 1) * 0.26, vals, width=0.26, color=[COL[k] for k in d.index], alpha=[1, 0.65, 0.35][j])
            ax.bar_label(bars, labels=["wiped out" if v <= -1 else f"{v:+.0%}" for v in d[cm]], fontsize=7, padding=2)
        ax.set_xticks(x, [NAME[k] for k in d.index], fontsize=8)
        ax.axhline(0, color="#333333", lw=1)
        ax.set_title(f"{SPLIT_NAME[split]}: return at 1x / 2x / 4x costs")
        ax.set_ylim(-1.1, 0.12)
        pct(ax)
        ax.grid(axis="x", visible=False)
    save(fig, "03_cost_stress_train_val", "results/baselines/summary.csv (bars left to right: 1x, 2x, 4x)")


# ---------------------------------------------------------------- phase IV


def label_balance() -> None:
    o = pd.read_parquet(RES / "opportunities.parquet")
    t = pd.read_parquet(RES / "phase5" / "opportunities.parquet")
    o = pd.concat([o, t])
    o = o[o.method == "ml"]
    d = o.groupby("split").exit_reason.value_counts(normalize=True).unstack().reindex(["train", "val", "test"])
    n = o.groupby("split").size().reindex(["train", "val", "test"])
    fig, ax = plt.subplots(figsize=(10, 3.4))
    cols = {"converge": GOOD, "timeout": "#bdbdbd", "stop": BAD, "window_end": "#7f7f7f"}
    left = np.zeros(3)
    labels = [f"{SPLIT_NAME[s]} ({n[s]:,} signals)" for s in d.index]
    for c, colr in cols.items():
        if c not in d:
            continue
        ax.barh(labels, d[c], left=left, color=colr, label=("label 1: " if c == "converge" else "label 0: ") + c.replace("_", " "))
        for i, v in enumerate(d[c]):
            if v > 0.06:
                ax.text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", color="white", fontsize=9)
        left += d[c].fillna(0).values
    pct(ax, "x")
    ax.grid(visible=False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.45), ncol=4, fontsize=8)
    ax.set_title("What the model learns to predict: only about 1 in 4 PCA+OPTICS signals converge")
    save(fig, "04_label_balance", "results/opportunities.parquet, results/phase5/opportunities.parquet (ML pairs, before slot limits)")


def threshold_sweep() -> None:
    t = pd.read_csv(RES / "phase4" / "threshold_sweep.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4))
    cmap = {"logistic_C0.1": "#d9d9d9", "logistic_C1.0": "#bdbdbd", "logistic_C10.0": "#9e9e9e", "xgboost_depth2": "#9db4cf", "xgboost_depth3": "#1d4e89"}
    for m, g in t.groupby("model"):
        a.plot(g.threshold, g.sharpe, marker="o", color=cmap.get(m, "#999999"), label=m)
        b.plot(g.threshold, g.trade_count, marker="o", color=cmap.get(m, "#999999"), label=m)
    chosen = t[(t.model == "xgboost_depth3") & (t.threshold.round(2) == 0.30)].iloc[0]
    a.scatter([0.30], [chosen.sharpe], s=180, facecolor="none", edgecolor="#1d4e89", lw=2, zorder=5)
    a.annotate(f"chosen: XGBoost depth 3, threshold 0.30\nSharpe {chosen.sharpe:.2f}, {int(chosen.trade_count)} trades", (0.30, chosen.sharpe),
               xytext=(30, -40), textcoords="offset points", arrowprops=dict(arrowstyle="->"), fontsize=8)
    four = t[(t.model == "xgboost_depth2") & (t.threshold.round(2) == 0.40)]
    if not four.empty:
        a.annotate(f"highest Sharpe, but only {int(four.trade_count.iloc[0])} trades: rejected", (0.40, four.sharpe.iloc[0]),
                   xytext=(20, -5), textcoords="offset points", fontsize=8, color=BAD, arrowprops=dict(arrowstyle="->", color=BAD))
    a.set_title("Validation Sharpe after costs, by model and threshold")
    a.set_xlabel("Probability threshold")
    a.axhline(0, color="#333333", lw=1)
    b.axhline(20, color=BAD, ls="--")
    b.text(0.31, 22, "20-trade minimum (set before results)", color=BAD, fontsize=8)
    b.set_title("Trades taken on validation (the higher the threshold, the fewer)")
    b.set_xlabel("Probability threshold")
    b.legend(fontsize=7)
    save(fig, "04_threshold_sweep", "results/phase4/threshold_sweep.csv")


def roc_curves() -> None:
    o = pd.read_parquet(RES / "opportunities.parquet")
    pv = pd.read_parquet(RES / "predictions.parquet").merge(o[["opp_id", "split", "label"]], on="opp_id")
    ot = pd.read_parquet(RES / "phase5" / "opportunities.parquet")
    pt = pd.read_parquet(RES / "phase5" / "predictions.parquet").merge(ot[["opp_id", "split", "label"]], on="opp_id")
    fig, ax = plt.subplots(figsize=(5.8, 5.2))
    for d, split in [(pv[pv.split == "train"], "train"), (pv[pv.split == "val"], "val"), (pt, "test")]:
        fpr, tpr, _ = roc_curve(d.label, d.prob)
        ax.plot(fpr, tpr, color=SPLIT_COL[split], lw=2, label=f"{SPLIT_NAME[split]}: AUC {roc_auc_score(d.label, d.prob):.2f}")
    ax.plot([0, 1], [0, 1], color="#999999", ls="--", label="coin flip: AUC 0.50")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("ROC: skill on training years fades to a coin flip")
    ax.legend(loc="lower right", fontsize=8)
    save(fig, "04_roc_curves", "results/predictions.parquet, results/phase5/predictions.parquet + labels")


def shap_bars() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharex=False)
    for ax, (path, title) in zip(axes, [(RES / "phase4" / "shap_importance.csv", "Validation 2021-23"), (RES / "phase5" / "shap_importance.csv", "Test 2024-26")]):
        s = pd.read_csv(path)
        col = [c for c in s.columns if c != "feature"][0]
        s = s.sort_values(col)
        ax.barh(s.feature, s[col], color="#1d4e89")
        ax.set_title(f"SHAP feature influence, {title}")
        ax.set_xlabel("Mean |SHAP| (how much the feature moves the prediction)")
        ax.grid(axis="y", visible=False)
    save(fig, "04_shap_importance", "results/phase4/shap_importance.csv, results/phase5/shap_importance.csv")


def random_filters() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    for ax, ph, split, model_ret in [
        (axes[0], "phase4", "val", json.loads((RES / "phase4" / "random_filter_summary.json").read_text())["model_validation_return"]),
        (axes[1], "phase5", "test", pd.read_csv(RES / "phase5" / "strategy_summary.csv").query("strategy == 'ml_filtered' and cost_mult == 1").total_return.iloc[0]),
    ]:
        r = pd.read_csv(RES / ph / "random_filter_runs.csv").total_return
        ax.hist(r, bins=25, color=COL["random"], alpha=0.8)
        ax.axvline(model_ret, color=COL["ml_filtered"], lw=2.5)
        ax.axvline(r.mean(), color="#333333", ls="--", lw=1)
        beat = (r > model_ret).mean()
        left_model = model_ret < r.mean()
        ax.text(model_ret, ax.get_ylim()[1] * 0.95, f"model {model_ret:+.2%} ", color=COL["ml_filtered"], fontsize=9, fontweight="bold",
                ha="right" if left_model else "left")
        ax.text(r.mean(), ax.get_ylim()[1] * 0.85, f" random average {r.mean():+.2%}", color="#333333", fontsize=8, ha="left" if left_model else "right")
        ax.set_title(f"{SPLIT_NAME[split]}: {beat:.0%} of 200 random filters beat the model")
        ax.set_xlabel("Total return, same number of trades")
        pct(ax, "x")
    axes[0].set_ylabel("Number of random runs")
    save(fig, "04_random_filters", "results/phase4/random_filter_runs.csv, results/phase5/random_filter_runs.csv")


# ---------------------------------------------------------------- phase V


def _test_equity(strategy: str, cm: int = 1) -> pd.Series:
    return pd.read_parquet(RES / "phase5" / f"{strategy}_{cm}x" / "equity.parquet").equity


def test_equity_and_drawdown() -> None:
    fig, (a, b) = plt.subplots(2, 1, figsize=(12, 7), sharex=True, gridspec_kw={"height_ratios": [1.4, 1]})
    for s in ["coint", "cash", "ml_filtered", "distance", "ml_nofilter"]:
        e = _test_equity(s)
        r = e / 1e4 - 1
        lw = 2.4 if s == "ml_filtered" else 1.3
        a.plot(r.index, r, color=COL[s], lw=lw, label=f"{NAME[s]}: {r.iloc[-1]:+.2%}")
        dd = e / e.cummax() - 1
        b.plot(dd.index, dd, color=COL[s], lw=lw)
    a.set_title("Final test equity curves, 2024 to 4 Dec 2026, 1x costs (run once, frozen model)")
    a.legend(fontsize=8, loc="lower left")
    pct(a)
    b.set_title("Drawdown: how far each account sat below its previous peak")
    pct(b)
    save(fig, "05_test_equity_drawdown", "results/phase5/*_1x/equity.parquet")


def test_cost_stress() -> None:
    s = pd.read_csv(RES / "phase5" / "strategy_summary.csv")
    s = s[s.strategy != "cash"].pivot(index="strategy", columns="cost_mult", values="total_return")
    order = ["ml_filtered", "coint", "ml_nofilter", "distance"]
    s = s.loc[order]
    fig, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(order))
    for j, cm in enumerate([1.0, 2.0, 4.0]):
        bars = ax.bar(x + (j - 1) * 0.26, s[cm], width=0.26, color=[COL[k] for k in order], alpha=[1, 0.65, 0.35][j])
        ax.bar_label(bars, labels=[f"{v:+.1%}" for v in s[cm]], fontsize=7.5, padding=2)
    ax.set_xticks(x, [NAME[k] for k in order])
    ax.axhline(0, color="#333333", lw=1)
    pct(ax)
    ax.grid(axis="x", visible=False)
    ax.set_title("Final test at 1x, 2x and 4x costs: cointegration's +1.5% becomes -14% at 2x")
    save(fig, "05_test_cost_stress", "results/phase5/strategy_summary.csv (bars left to right: 1x, 2x, 4x)")


def t_stats() -> None:
    t = pd.read_csv(RES / "stats" / "t_stats.csv")
    t = t[(t.cost_mult == 1) & (t.strategy != "cash")].dropna(subset=["t_newey_west"])
    order = ["ml_filtered", "ml_nofilter", "coint", "distance"]
    fig, ax = plt.subplots(figsize=(10, 4))
    for i, s in enumerate(order):
        for j, split in enumerate(["train", "val", "test"]):
            r = t[(t.strategy == s) & (t.split == split)]
            if r.empty:
                continue
            v = r.t_newey_west.iloc[0]
            yy = i + (j - 1) * 0.22
            ax.scatter(v, yy, color=SPLIT_COL[split], s=45, zorder=3, label=SPLIT_NAME[split] if i == 1 else None)
            ax.text(v + 0.3, yy, f"{v:.2f}", va="center", fontsize=7)
    ax.axvspan(-1.96, 1.96, color="#eeeeee", zorder=0)
    ax.axvline(0, color="#333333", lw=1)
    ax.text(0, 3.45, "grey band: |t| < 1.96, not distinguishable from zero at 5%", fontsize=7.5, color="#555555", ha="center")
    ax.set_yticks(range(len(order)), [NAME[s] for s in order])
    ax.set_xlim(-14, 3)
    ax.set_xlabel("Newey-West t-stat of the mean daily return")
    ax.set_title("Is any return more than luck? No strategy is significantly above zero")
    ax.legend(loc="upper left", fontsize=8)
    ax.set_ylim(3.6, -0.6)
    save(fig, "05_t_stats", "results/stats/t_stats.csv (1x costs)")


def test_by_year() -> None:
    rows = []
    for s in ["ml_filtered", "ml_nofilter", "coint", "distance"]:
        d = pd.read_csv(RES / "phase5" / f"{s}_by_year.csv")
        d["strategy"] = s
        rows.append(d)
    d = pd.concat(rows)
    retcol = [c for c in d.columns if "return" in c][0]
    yearcol = d.columns[0]
    p = d.pivot(index=yearcol, columns="strategy", values=retcol)[["ml_filtered", "ml_nofilter", "coint", "distance"]]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(len(p))
    for j, s in enumerate(p.columns):
        ax.bar(x + (j - 1.5) * 0.2, p[s], width=0.2, color=COL[s], label=NAME[s])
    ax.set_xticks(x, p.index.astype(str))
    ax.axhline(0, color="#333333", lw=1)
    pct(ax)
    ax.legend(fontsize=8, ncol=2)
    ax.grid(axis="x", visible=False)
    ax.set_title("Final test by calendar year, 1x costs")
    save(fig, "05_test_by_year", "results/phase5/*_by_year.csv")


# ---------------------------------------------------------------- research (diagnose and optimise)


def gross_vs_net() -> None:
    d = pd.read_csv(RESEARCH / "diagnosis_by_method.csv").set_index(["method", "split"])
    order = [("ml", "train"), ("ml", "val"), ("coint", "train"), ("coint", "val"), ("distance", "train"), ("distance", "val")]
    nm = {"ml": "PCA+OPTICS", "coint": "Coint only", "distance": "Distance"}
    labels = [f"{nm[m]}\n{SPLIT_NAME[s].split(' ')[0]}" for m, s in order]
    g = [d.loc[k, "gross_usd"] for k in order]
    c = [-(d.loc[k, "fees_usd"] + d.loc[k, "borrow_usd"]) for k in order]
    n = [d.loc[k, "net_usd"] for k in order]
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(x - 0.27, g, 0.27, color="#9db4cf", label="gross profit before costs")
    ax.bar(x, c, 0.27, color="#bdbdbd", label="fees + borrow")
    b = ax.bar(x + 0.27, n, 0.27, color=[GOOD if v > 0 else BAD for v in n], label="net profit")
    ax.bar_label(b, labels=[f"{v:+.2f}" for v in n], fontsize=8, padding=2)
    ax.set_xticks(x, labels, fontsize=8)
    ax.axhline(0, color="#333333", lw=1)
    ax.set_ylabel("USD per trade ($1,000 legs)")
    ax.legend(handles=[Patch(color="#9db4cf", label="gross profit before costs"), Patch(color="#bdbdbd", label="fees + borrow"),
                       Patch(color=GOOD, label="net profit"), Patch(color=BAD, label="net loss")], fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.set_title("Where the edge dies: our pairs earn \\$2-5 a trade before costs, and costs take about \\$2.50")
    save(fig, "06_gross_vs_net", "research/out/diagnosis_by_method.csv (every train/val signal replayed alone)")


def net_by_gap() -> None:
    d = pd.read_csv(RESEARCH / "diagnosis_by_gap_vs_cost.csv")
    d = d[d.method == "ml"]
    order = list(dict.fromkeys(d.gap_vs_cost))
    fig, ax = plt.subplots(figsize=(10, 3.8))
    x = np.arange(len(order))
    for j, split in enumerate(["train", "val"]):
        v = d[d.split == split].set_index("gap_vs_cost").reindex(order)
        bars = ax.bar(x + (j - 0.5) * 0.38, v.net_usd, 0.38, color=SPLIT_COL[split], label=SPLIT_NAME[split])
        ax.bar_label(bars, labels=[f"n={int(n)}" for n in v.n], fontsize=7, padding=2)
    ax.set_xticks(x, [f"{o} the fee" for o in order], fontsize=8)
    ax.axhline(0, color="#333333", lw=1)
    ax.set_ylabel("Net USD per trade")
    ax.set_xlabel("Expected gap (dollars made if the spread fully closes) compared with the \\$2 round-trip fee")
    ax.legend(fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.set_title("Small gaps lose in both periods; big gaps make money in both")
    save(fig, "06_net_by_gap", "research/out/diagnosis_by_gap_vs_cost.csv (PCA+OPTICS pairs)")


def variants_train_vs_val() -> None:
    v = pd.read_csv(RESEARCH / "variants_table.csv")
    v = v.dropna(subset=["ML train 1x %", "ML val 1x %"])
    ref = v[v.family == "reference"].iloc[0]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(v["ML train 1x %"], v["ML val 1x %"], color="#9e9e9e", s=30)
    ax.scatter([ref["ML train 1x %"]], [ref["ML val 1x %"]], color="#333333", s=80, marker="s", label="frozen rules")
    pick = v[v.variant == "gap >= 10x costs"]
    if not pick.empty:
        ax.scatter(pick["ML train 1x %"], pick["ML val 1x %"], color=COL["ml_filtered"], s=110, marker="*", label="picked on train: cost-aware entry 10x")
    for name, short in [("beta-weighted legs", "beta-weighted legs"), ("Kalman hedge ratio (delta 1e-4)", "Kalman hedge"),
                        ("different-group pairs only", "different-group pairs"), ("rolling 120d hedge ratio", "rolling 120d hedge"),
                        ("skip when VIX > 30", "skip VIX > 30"), ("no near-twins: spread std >= 1%", "no near-twins")]:
        r = v[v.variant == name]
        if not r.empty:
            ax.annotate(short, (r["ML train 1x %"].iloc[0], r["ML val 1x %"].iloc[0]), xytext=(5, 4), textcoords="offset points", fontsize=7.5, color="#555555")
    ax.axhline(0, color="#333333", lw=1)
    ax.axvline(0, color="#333333", lw=1)
    ax.axhline(ref["ML val 1x %"], color="#333333", ls=":", lw=1)
    ax.axvline(ref["ML train 1x %"], color="#333333", ls=":", lw=1)
    ax.set_xlabel("Train 2012-20 return, %")
    ax.set_ylabel("Validation 2021-23 return, %")
    ax.set_title("28 one-at-a-time ideas: shining on train rarely carries over to validation")
    ax.legend(fontsize=8, loc="lower right")
    save(fig, "06_variants_train_vs_val", "research/out/variants_table.csv")


def second_look() -> None:
    r = json.loads((RESEARCH / "second_look" / "results.json").read_text())
    key = r["selected_on_train"]
    official = pd.read_csv(RES / "phase5" / "strategy_summary.csv").query("strategy == 'ml_nofilter'").set_index("cost_mult").total_return
    cms = ["1x", "2x", "4x"]
    a = [official[float(c[0])] for c in cms]
    b = [r[key][c]["total_return"] for c in cms]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    x = np.arange(3)
    b1 = ax.bar(x - 0.2, a, 0.4, color=COL["ml_nofilter"], label="frozen rules (official Phase V, PCA+OPTICS pairs, no filter)")
    b2 = ax.bar(x + 0.2, b, 0.4, color=COL["ml_filtered"], label="cost-aware entry 10x (picked on train)")
    ax.bar_label(b1, labels=[f"{v:+.1%}" for v in a], fontsize=8, padding=2)
    ax.bar_label(b2, labels=[f"{v:+.1%}" for v in b], fontsize=8, padding=2)
    ax.set_xticks(x, [f"{c} costs" for c in cms])
    ax.axhline(0, color="#333333", lw=1)
    pct(ax)
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(axis="x", visible=False)
    ax.set_title("Labelled second look at 2024-26 (not a clean test): it loses less, but still loses")
    save(fig, "06_second_look", "research/out/second_look/results.json, results/phase5/strategy_summary.csv")


# Charts already made by earlier phases' own scripts, copied here so the guide and slides have one folder.
COPIED = {
    "02_multiple_testing.png": "docs/figures/multiple_testing.png",  # scripts/diary_figures.py
    "06_exits.png": "research/figures/01_exits.png",  # research/01_diagnose.py
    "06_grid_entry_stop.png": "research/figures/02_grid_A.png",  # research/02_grid.py
    "06_research_summary.png": "research/figures/07_summary.png",  # research/07_summary_figure.py
    "A1_grid_exit_timeout.png": "research/figures/02_grid_B.png",  # research/02_grid.py
    "A2_variants_sharpe_train_vs_val.png": "research/figures/05_train_vs_val.png",  # research/05_select.py
    "A3_shap_distribution_test.png": "results/phase5/shap_distribution.png",  # analyst2/phase5.py
    "A4_baseline_equity_official.png": "results/baselines/equity_curves.png",  # scripts/run_baselines.py
    "A5_research_gross_vs_net_original.png": "research/figures/01_gross_vs_net.png",
    "A6_research_net_by_gap_original.png": "research/figures/01_net_by_gap.png",
    # Syahid's Phase VI method figures (python -m analyst1.make_figures)
    "A7_phase6_pca_variance.png": "docs/figures/phase6_pca_variance.png",
    "A8_phase6_clusterer_comparison.png": "docs/figures/phase6_clusterer_comparison.png",
    "A9_phase6_example_pair.png": "docs/figures/phase6_example_pair.png",
}


def copy_existing() -> None:
    import shutil

    for dst, src in COPIED.items():
        if not (REPO_ROOT / src).exists():
            print(f"  skipped {dst}: {src} not found")
            continue
        shutil.copyfile(REPO_ROOT / src, OUT / dst)
        print(f"  {dst} (copied from {src})")


def filter_effect() -> dict:
    """Return and trade count with no filter, a random filter and the ML filter, on validation and test (1x costs)."""
    b = pd.read_csv(RES / "baselines" / "summary.csv")
    nf = b[(b.strategy == "ml_nofilter") & (b.split == "val") & (b.cost_mult == 1.0)].iloc[0]
    s = pd.read_csv(RES / "phase5" / "strategy_summary.csv")
    s1 = s[s.cost_mult == 1.0].set_index("strategy")
    rv = json.loads((RES / "phase4" / "random_filter_summary.json").read_text())
    rt = json.loads((RES / "phase5" / "random_filter_summary.json").read_text())
    vs = json.loads((RES / "phase4" / "validation_summary.json").read_text())["winner"]
    r = lambda x: round(float(x) * 100, 2)
    return {
        "val": {"nofilter": [r(nf.total_return), int(nf.n_trades)], "random": [r(rv["mean_return"]), round(rv["mean_executed_trades"])],
                "ml": [r(vs["validation_total_return"]), int(vs["validation_trades"])]},
        "test": {"nofilter": [r(s1.loc["ml_nofilter", "total_return"]), int(s1.loc["ml_nofilter", "n_trades"])],
                 "random": [r(rt["mean_return"]), round(rt["mean_executed_trades"])],
                 "ml": [r(rt["model_test_return"]), int(rt["model_test_trades"])]},
    }


def multiple_testing_numbers() -> dict:
    """Per-window averages over train and validation: tests run, pairs passing, passes expected by luck at 5%."""
    ts = pd.read_csv(RES / "pairs" / "tests_summary.csv")
    ts = ts[ts.split.isin(["train", "val"])]
    out = {}
    for m in ["coint", "ml"]:
        g = ts[ts.method == m]
        out[m] = [round(g.n_coint_tests.mean()), round(g.n_selected.mean(), 1), round(g.expected_false_passes_at_5pct.mean(), 1)]
    return out


def exit_numbers() -> dict:
    """PCA+OPTICS pairs, every train+validation signal replayed alone: trades and net USD by exit reason."""
    e = pd.read_csv(RESEARCH / "diagnosis_by_exit.csv")
    e = e[e.method == "ml"].copy()
    e["total"] = e.n * e.net_usd
    g = e.groupby("exit").agg(n=("n", "sum"), total=("total", "sum"))
    return {k: [int(r.n), round(r.total), round(r.total / r.n, 1)] for k, r in g.iterrows()}


def variant_numbers() -> dict:
    """Frozen rules vs cost-aware entry (gap >= 10x costs), train and validation at 1x and 2x costs."""
    v = pd.read_csv(RESEARCH / "variants_table.csv").set_index("variant")
    cols = ["ML train 1x %", "ML train 2x %", "ML val 1x %", "ML val 2x %"]
    return {k: [round(v.loc[name, c], 1) for c in cols] for k, name in
            [("frozen", "frozen rules (reference)"), ("gap10", "gap >= 10x costs"), ("beta", "beta-weighted legs"),
             ("kalman", "Kalman hedge ratio (delta 1e-5)"), ("vix25", "skip when VIX > 25"), ("diffgroup", "different-group pairs only")]}


def model_numbers() -> dict:
    """Best validation result per ML filter model with at least 20 trades (the pre-set minimum)."""
    s = pd.read_csv(RES / "phase4" / "threshold_sweep.csv")
    s = s[s.trade_count >= 20].sort_values("sharpe", ascending=False).groupby("model").head(1)
    return {r.model: [round(r.sharpe, 2), round(r.total_return * 100, 2), int(r.trade_count), r.threshold] for r in s.itertuples()}


def deck_data() -> None:
    """Numbers for the native PowerPoint charts in docs/slides/build_deck.js, read from saved results."""
    s = pd.read_csv(RES / "phase5" / "strategy_summary.csv").pivot(index="strategy", columns="cost_mult", values="total_return")
    m = pd.read_csv(RESEARCH / "diagnosis_by_method.csv").set_index(["method", "split"])
    sl = json.loads((RESEARCH / "second_look" / "results.json").read_text())
    from PIL import Image

    d = {
        "test": {k: [round(s.loc[k, c] * 100, 2) for c in [1.0, 2.0, 4.0]] for k in s.index},
        "random_test": round(json.loads((RES / "phase5" / "random_filter_summary.json").read_text())["mean_return"] * 100, 2),
        "diag": {f"{a}_{b}": [round(m.loc[(a, b), "gross_usd"], 2), round(-(m.loc[(a, b), "fees_usd"] + m.loc[(a, b), "borrow_usd"]), 2),
                              round(m.loc[(a, b), "net_usd"], 2)] for a, b in m.index},
        "second": [round(sl["gap >= 10x costs"][c]["total_return"] * 100, 1) for c in ["1x", "2x", "4x"]],
        "funnel": [[name, round(v, 1)] for name, v in funnel_stages()],
        "multiple_testing": multiple_testing_numbers(),
        "exits": exit_numbers(),
        "variants": variant_numbers(),
        "models": model_numbers(),
        "filter_effect": filter_effect(),
        "img": {p.stem: list(Image.open(p).size) for p in sorted(OUT.glob("*.png"))},
    }
    dst = REPO_ROOT / "docs" / "slides" / "deck_data.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(d, indent=1))
    print(f"  {dst.relative_to(REPO_ROOT)}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"Writing charts to {OUT}")
    for f in [
        pipeline, headline,
        universe_and_windows, windows_timeline, price_vs_returns,
        pca_variance, cluster_map, clusterer_comparison, selection_funnel, beta_distribution, example_pair,
        annotated_trade, baseline_equity, exit_mix, cost_stress_trainval,
        label_balance, threshold_sweep, roc_curves, shap_bars, random_filters,
        test_equity_and_drawdown, test_cost_stress, t_stats, test_by_year,
        gross_vs_net, net_by_gap, variants_train_vs_val, second_look, copy_existing, deck_data,
    ]:
        f()


if __name__ == "__main__":
    main()
