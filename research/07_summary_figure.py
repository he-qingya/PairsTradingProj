"""Step 7: one summary chart for the slides: frozen rules vs the variant picked on train, in each period.
Reads out/selection.json and out/second_look/results.json (it runs no backtest).
Run from the repo root:  python research/07_summary_figure.py
"""
import json

import lib
from lib import FIG, OUT

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sel = json.loads((OUT / "selection.json").read_text())
sl = json.loads((OUT / "second_look" / "results.json").read_text())
pick, ref = sel["selected"], "frozen rules (reference)"
periods = ["Train 2012-20\n(used to pick)", "Validation 2021-23\n(used to check)", "2024-26 second look\n(not a clean test)"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, k in zip(axes, ("1x", "2x")):
    for i, (name, color, lab) in enumerate([(ref, "#9d9d9d", "Frozen rules"), (pick, "#4c78a8", f"Cost-aware entry ({pick})")]):
        s = sel[name]
        vals = [s[f"train_return_{k}"], s[f"val_return_{k}"], sl[name][k]["total_return"]]
        bars = ax.bar(np.arange(3) + (i - 0.5) * 0.38, np.array(vals) * 100, 0.38, color=color, label=lab)
        ax.bar_label(bars, fmt="%+.1f%%", fontsize=8, padding=2)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(range(3), periods, fontsize=8)
    ax.set_title(f"{k} costs", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Total return on the USD 10,000 account (%)")
axes[0].set_ylim(-14, 13)
axes[0].legend(fontsize=8, loc="lower left")
fig.suptitle("PCA+OPTICS pairs: skipping trades whose gap is too small to pay the fees cuts the losses, "
             "most of all at higher costs, but does not create a profit after 2020", fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "07_summary.png", dpi=150)
print("saved figures/07_summary.png")
