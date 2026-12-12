"""Charts referenced from docs/DIARY.md. Run from the repo root: python -m scripts.diary_figures"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from common.config import REPO_ROOT

FIG = REPO_ROOT / "docs" / "figures"


def multiple_testing() -> None:
    ts = pd.read_csv(REPO_ROOT / "results" / "pairs" / "tests_summary.csv")
    ts = ts[ts["split"].isin(["train", "val"]) & ts["method"].isin(["coint", "ml"])]
    avg = ts.groupby("method")[["n_candidates", "n_selected", "expected_false_passes_at_5pct"]].mean()
    labels = {"coint": "Cointegration only (every pair)", "ml": "PCA + OPTICS first (same-cluster pairs)"}
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, m in zip(axes, ["coint", "ml"]):
        vals = [avg.loc[m, "n_selected"], avg.loc[m, "expected_false_passes_at_5pct"]]
        bars = ax.bar(["Pass the screen", "Expected by luck\n(5% of tests)"], vals, color=["#1b9e77", "#d95f02"])
        ax.bar_label(bars, fmt="%.0f", padding=2)
        ax.set_title(f"{labels[m]}\n{avg.loc[m, 'n_candidates']:,.0f} tests per window", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylim(0, max(vals) * 1.2)
    axes[0].set_ylabel("Pairs per window (train + validation average)")
    fig.suptitle("Clustering first cuts the tests about 30-fold, so far fewer fluke pairs get through")
    fig.tight_layout()
    fig.savefig(FIG / "multiple_testing.png", dpi=150)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    multiple_testing()
    print(f"Wrote charts to {FIG}")
