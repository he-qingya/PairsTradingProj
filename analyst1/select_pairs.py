"""Phase II main script: choose pairs for every window with all three methods.

Run from the repo root:
    python -m analyst1.select_pairs            # reuses the cached pair statistics if present
    python -m analyst1.select_pairs --refresh  # recomputes every Engle-Granger test (~15 min)

Writes (A6 formats):
    results/pairs/selected_pairs.csv     the pairs each method trades, per window
    results/pairs/candidates_all.csv     every pair each method considered, with selected + reject_reason
and supporting files:
    results/pairs/pair_stats_all.parquet formation statistics for every eligible pair (the cache)
    results/pairs/clusters.csv           each ETF's cluster per window and method (optics, dbscan, kmeans)
    results/pairs/cluster_comparison.csv OPTICS vs DBSCAN vs k-means, per window
    results/pairs/tests_summary.csv      how many tests each method ran and how many passed (multiple testing)
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analyst1.clustering import (CLUSTERERS, cluster_summary, formation_returns, load_settings,
                                 pca_fingerprints, same_cluster_pairs)
from analyst1.screening import STAT_COLUMNS, reject_reasons, window_pair_stats
from common.config import REPO_ROOT, load_config
from common.data import load_close, load_universe, load_windows

OUT_DIR = REPO_ROOT / "results" / "pairs"
STATS_CACHE = OUT_DIR / "pair_stats_all.parquet"

SELECTED_COLUMNS = ["window_id", "method", "etf1", "etf2", "alpha", "beta", "spread_mean",
                    "spread_std", "half_life", "coint_pvalue", "n_crossings", "cluster_id",
                    "same_group"]
CANDIDATE_COLUMNS = SELECTED_COLUMNS + ["selected", "reject_reason", "ssd"]


def _stats_job(args):
    window_id, close_formation = args
    return window_pair_stats(window_id, close_formation)


def compute_all_stats(close: pd.DataFrame, windows: pd.DataFrame, refresh: bool = False,
                      workers: int = 4) -> pd.DataFrame:
    """Formation statistics for every eligible pair in every window (cached)."""
    if STATS_CACHE.exists() and not refresh:
        return pd.read_parquet(STATS_CACHE)
    jobs = [(w.window_id, close.loc[w.formation_start:w.formation_end])
            for w in windows.itertuples()]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        frames = list(pool.map(_stats_job, jobs))
    stats = pd.concat(frames, ignore_index=True)[STAT_COLUMNS]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats.to_parquet(STATS_CACHE, index=False)
    return stats


def run_clustering(close: pd.DataFrame, windows: pd.DataFrame, settings: dict):
    """Cluster labels (long table) and the per-window comparison of the three methods."""
    label_rows, summary_rows = [], []
    for w in windows.itertuples():
        rets = formation_returns(close.loc[w.formation_start:w.formation_end])
        fp, evr = pca_fingerprints(rets, settings)
        for name, fn in CLUSTERERS.items():
            labels = fn(fp, settings)
            for ticker, cid in labels.items():
                label_rows.append({"window_id": w.window_id, "clusterer": name,
                                   "ticker": ticker, "cluster_id": int(cid)})
            summary_rows.append({"window_id": w.window_id, "split": w.split, "clusterer": name,
                                 "pca_variance_explained": float(evr.sum()),
                                 **cluster_summary(fp, labels)})
    return pd.DataFrame(label_rows), pd.DataFrame(summary_rows)


def build_candidates(stats: pd.DataFrame, labels: pd.DataFrame, universe: pd.DataFrame,
                     cfg: dict) -> pd.DataFrame:
    """One row per (window, method, pair) that the method considered."""
    group = universe.set_index("ticker")["group"]
    s = stats.copy()
    s["same_group"] = (s["etf1"].map(group) == s["etf2"].map(group))
    s["screen_reason"] = reject_reasons(s, cfg)
    top_n = cfg["pair_screening"]["distance_top_n"]

    optics = labels[labels["clusterer"] == "optics"].set_index(["window_id", "ticker"])["cluster_id"]
    cid1 = optics.reindex(pd.MultiIndex.from_arrays([s["window_id"], s["etf1"]])).to_numpy()
    cid2 = optics.reindex(pd.MultiIndex.from_arrays([s["window_id"], s["etf2"]])).to_numpy()
    in_cluster = (cid1 == cid2) & (cid1 >= 0)

    # ml: only same-cluster pairs are candidates; selected if they pass the screen
    ml = s[in_cluster].copy()
    ml["method"] = "ml"
    ml["cluster_id"] = cid1[in_cluster].astype(int)
    ml["selected"] = ml["screen_reason"] == ""
    ml["reject_reason"] = ml["screen_reason"]

    # coint: every pair is a candidate; same screen, no clustering
    co = s.copy()
    co["method"] = "coint"
    co["cluster_id"] = np.nan
    co["selected"] = co["screen_reason"] == ""
    co["reject_reason"] = co["screen_reason"]

    # distance: every pair ranked by SSD; the top N are selected, no screen
    di = s.copy()
    di["method"] = "distance"
    di["cluster_id"] = np.nan
    di["ssd_rank"] = di.groupby("window_id")["ssd"].rank(method="first")
    di["selected"] = di["ssd_rank"] <= top_n
    di["reject_reason"] = np.where(di["selected"], "", f"not in the {top_n} smallest SSD")

    cand = pd.concat([ml, co, di], ignore_index=True)
    cand["cluster_id"] = cand["cluster_id"].astype("Int64")
    return cand[CANDIDATE_COLUMNS].sort_values(["window_id", "method", "etf1", "etf2"],
                                               ignore_index=True)


def tests_summary(cand: pd.DataFrame, windows: pd.DataFrame) -> pd.DataFrame:
    """How many pairs each method tested and selected, per window (multiple testing)."""
    g = cand.groupby(["window_id", "method"])
    out = pd.DataFrame({
        "n_candidates": g.size(),
        "n_coint_tests": g.size(),  # every candidate gets an Engle-Granger test
        "n_selected": g["selected"].sum(),
    }).reset_index()
    # the distance method does not use the test to choose, so it ran 0 deciding tests
    out.loc[out["method"] == "distance", "n_coint_tests"] = 0
    out["pass_rate"] = np.where(out["method"] == "distance", np.nan,
                                out["n_selected"] / out["n_candidates"])
    out["expected_false_passes_at_5pct"] = np.where(out["method"] == "distance", np.nan,
                                                    out["n_coint_tests"] * 0.05)
    return out.merge(windows[["window_id", "split"]], on="window_id")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true", help="recompute every pair test")
    args = ap.parse_args()

    cfg, settings = load_config(), load_settings()
    close, windows, universe = load_close(), load_windows(), load_universe()

    print("1/4 Pair statistics for every eligible pair (formation windows only)...")
    stats = compute_all_stats(close, windows, refresh=args.refresh)
    print(f"    {len(stats):,} pair-window tests")

    print("2/4 PCA and clustering (OPTICS main; DBSCAN and k-means for comparison)...")
    labels, comparison = run_clustering(close, windows, settings)

    print("3/4 Screening and the three methods...")
    cand = build_candidates(stats, labels, universe, cfg)
    selected = cand[cand["selected"]][SELECTED_COLUMNS].reset_index(drop=True)

    # how DBSCAN and k-means clusters would have done under the same screen
    passed = set(map(tuple, stats.loc[reject_reasons(stats, cfg) == "", ["window_id", "etf1", "etf2"]]
                     .to_numpy()))
    n_pass = []
    for row in comparison.itertuples():
        lab = labels[(labels.window_id == row.window_id) & (labels.clusterer == row.clusterer)]
        pairs = same_cluster_pairs(lab.set_index("ticker")["cluster_id"])
        n_pass.append(sum((row.window_id, a, b) in passed for a, b in pairs))
    comparison["n_pairs_passing_screen"] = n_pass
    comparison["pass_rate"] = comparison["n_pairs_passing_screen"] / comparison["n_candidate_pairs"].replace(0, np.nan)

    print("4/4 Writing files...")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    selected.to_csv(OUT_DIR / "selected_pairs.csv", index=False, float_format="%.10g")
    cand.to_csv(OUT_DIR / "candidates_all.csv.gz", index=False, float_format="%.6g")
    labels.to_csv(OUT_DIR / "clusters.csv", index=False)
    comparison.to_csv(OUT_DIR / "cluster_comparison.csv", index=False, float_format="%.4f")
    ts = tests_summary(cand, windows)
    ts.to_csv(OUT_DIR / "tests_summary.csv", index=False, float_format="%.4f")

    print("\nSelected pairs per method and split:")
    print(selected.merge(windows[["window_id", "split"]]).pivot_table(
        index="split", columns="method", values="etf1", aggfunc="count").to_string())
    print("\nClustering comparison (averages over windows):")
    print(comparison.groupby("clusterer")[["n_clusters", "n_noise", "n_candidate_pairs",
                                           "n_pairs_passing_screen", "pass_rate", "silhouette"]]
          .mean().round(3).to_string())


if __name__ == "__main__":
    main()
