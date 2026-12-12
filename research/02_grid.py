"""Step 2: trade-rule grids for the PCA+OPTICS pairs, shown as heatmaps (not one cherry-picked best).

Grid A: entry z x stop z (exit 0.5, 20-day timeout as frozen).
Grid B: exit z x timeout days (entry 2, stop 3.5 as frozen).
Each cell is a full backtest through research/engine.py, on train (2012-2020) and validation
(2021-2023) separately, at 1x costs (heatmaps) and 2x costs (logged for the selection step). Every cell
is logged in out/variant_log.csv (stage "grid"). If a rule is genuinely better, the good region
should sit in the same place in both periods.

Run from the repo root:  python research/02_grid.py
"""
import lib
from lib import FIG, OUT

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ENTRY = [1.5, 1.75, 2.0, 2.25, 2.5, 3.0]
STOP = [3.0, 3.5, 4.0, 5.0, 99.0]
EXIT = [0.0, 0.25, 0.5, 0.75, 1.0]
HOLD = [10, 20, 30, 40, 60]


def main():
    lib.reset_log("grid")
    rows = []
    for split in ("train", "val"):
        for e in ENTRY:
            for s in STOP:
                if s <= e + 0.5:
                    continue
                for k in (1.0, 2.0):
                    r, _, _ = lib.run_logged(f"entry {e} / stop {s}", "grid entry x stop",
                                             {"cfg": dict(entry_z=e, stop_z=s)}, "ml", split, k, stage="grid")
                    rows.append(dict(r, grid="A", a=e, b=s))
        for x in EXIT:
            for h in HOLD:
                for k in (1.0, 2.0):
                    r, _, _ = lib.run_logged(f"exit {x} / hold {h}", "grid exit x hold",
                                             {"cfg": dict(exit_z=x, max_hold_days=h)}, "ml", split, k, stage="grid")
                    rows.append(dict(r, grid="B", a=x, b=h))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "grid.csv", index=False)

    for grid, (al, bl, bt) in {"A": ("Entry |z|", "Stop |z|", lambda v: "none" if v > 50 else f"{v:g}"),
                               "B": ("Exit |z|", "Timeout (days)", lambda v: f"{v:g}")}.items():
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"wspace": 0.35})
        for ax, split in zip(axes, ("train", "val")):
            g = df[(df.grid == grid) & (df.split == split) & (df.cost_mult == 1)].pivot(index="a", columns="b", values="total_return") * 100
            im = ax.imshow(g.values, cmap="RdYlGn", vmin=-12, vmax=12, aspect="auto")
            ax.set_xticks(range(g.shape[1]), [bt(v) for v in g.columns])
            ax.set_yticks(range(g.shape[0]), [f"{v:g}" for v in g.index])
            for i in range(g.shape[0]):
                for j in range(g.shape[1]):
                    v = g.values[i, j]
                    if np.isfinite(v):
                        ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=8)
            ref = (2.0, 3.5) if grid == "A" else (0.5, 20)
            if ref[0] in g.index and ref[1] in g.columns:
                ax.add_patch(plt.Rectangle((list(g.columns).index(ref[1]) - 0.5, list(g.index).index(ref[0]) - 0.5),
                                           1, 1, fill=False, lw=2, ec="black"))
            ax.set_xlabel(bl)
            ax.set_ylabel(al)
            ax.set_title({"train": "Train 2012-2020", "val": "Validation 2021-2023"}[split])
        fig.colorbar(im, ax=axes, label="Total return %, 1x costs", shrink=0.8)
        fig.suptitle("PCA+OPTICS pairs: total return by rule (black box = frozen rule). "
                     "No region is green in both periods" if grid == "A" else
                     "PCA+OPTICS pairs: total return by exit band and timeout (black box = frozen rule)", fontsize=10)
        fig.savefig(FIG / f"02_grid_{grid}.png", dpi=150, bbox_inches="tight")
    print(df.pivot_table(index=["grid", "a", "b"], columns=["split", "cost_mult"], values="total_return").mul(100).round(2))


if __name__ == "__main__":
    main()
