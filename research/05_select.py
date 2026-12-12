"""Step 5: pick ONE improvement using train only, confirm it on validation, and correct for how many
ideas we tried (deflated Sharpe ratio).

Selection rule (written down here before this script was first run):
  among every PCA+OPTICS rule variant we backtested (grid + one-at-a-time variants), pick the one with
  the highest TRAIN Sharpe at 1x costs, among those with at least 150 train trades and a positive
  train return at 2x costs (so it is not a cost-fragile fluke). Validation is not used to pick.
Confirmation: report its validation return and Sharpe at 1x and 2x next to the frozen rules.

Deflated Sharpe (Bailey and Lopez de Prado, 2014): the best of N tries looks good partly by luck.
It asks: given N tries and how much their Sharpes varied, what is the chance the winner's true
Sharpe is above zero? Values near 1 = convincing; near 0.5 or below = could easily be luck.

Writes out/selection.json (read by 06_second_look.py), out/selection.md and figures/05_*.png.
Run from the repo root:  python research/05_select.py
"""
import json

import lib
from lib import FIG, OUT

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402

MIN_TRAIN_TRADES = 150
# Two Kalman versions were run informally before the logged runs (a z-score scaled by the filter's own
# forecast error, which traded only 3-4 times). They count as tries too.
UNLOGGED_TRIES = 2


def psr(sr, sr0, T, skew, kurt):
    """Probabilistic Sharpe ratio: P(true daily Sharpe > sr0)."""
    return float(norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)))


def expected_max_sr(n, var):
    g = 0.5772156649
    return float(np.sqrt(var) * ((1 - g) * norm.ppf(1 - 1 / n) + g * norm.ppf(1 - 1 / (n * np.e))))


def main():
    log = pd.read_csv(OUT / "variant_log.csv")
    ml = log[(log.method == "ml") & log.stage.isin(["grid", "variants"])]
    key = ["variant"]
    tr1 = ml[(ml.split == "train") & (ml.cost_mult == 1)].drop_duplicates(key).set_index("variant")
    va1 = ml[(ml.split == "val") & (ml.cost_mult == 1)].drop_duplicates(key).set_index("variant")
    tr2 = ml[(ml.split == "train") & (ml.cost_mult == 2)].drop_duplicates(key).set_index("variant")
    va2 = ml[(ml.split == "val") & (ml.cost_mult == 2)].drop_duplicates(key).set_index("variant")

    # every distinct ML configuration tried (rules, grid cells, ML models), random controls excluded
    meta = log[(log.stage == "meta") & (log.family != "random control")]
    n_tries = tr1.index.nunique() + meta.variant.nunique() + UNLOGGED_TRIES

    eligible = tr1[(tr1.n_trades >= MIN_TRAIN_TRADES) & tr1.index.isin(tr2.index[tr2.total_return > 0])]
    pick = eligible.sharpe.idxmax()
    ref = "frozen rules (reference)"

    sr_var = tr1.daily_sharpe.var(ddof=1)
    sr0 = expected_max_sr(n_tries, sr_var)
    out = {"selection_rule": f"max train Sharpe (1x), >= {MIN_TRAIN_TRADES} train trades, train return > 0 at 2x",
           "n_tries": int(n_tries), "selected": pick, "family": tr1.loc[pick, "family"],
           "expected_best_daily_sharpe_by_luck": sr0}
    for name in (pick, ref):
        t, v = tr1.loc[name], va1.loc[name]
        out[name] = {
            "train_return_1x": t.total_return, "train_return_2x": tr2.loc[name].total_return,
            "train_sharpe": t.sharpe, "train_trades": int(t.n_trades),
            "val_return_1x": v.total_return, "val_return_2x": va2.loc[name].total_return,
            "val_sharpe": v.sharpe, "val_trades": int(v.n_trades),
            "train_deflated_sharpe": psr(t["daily_sharpe"], sr0, t["n_days"], t["skew"], t["kurtosis"]),
            "train_prob_sharpe_above_0": psr(t["daily_sharpe"], 0, t["n_days"], t["skew"], t["kurtosis"]),
            "val_prob_sharpe_above_0": psr(v["daily_sharpe"], 0, v["n_days"], v["skew"], v["kurtosis"]),
        }
    # what would the train-best grid cell (no 2x filter) have done?
    best_any = tr1.sharpe.idxmax()
    out["train_best_without_safeguards"] = {"variant": best_any, "train_sharpe": tr1.loc[best_any, "sharpe"],
                                            "train_return": tr1.loc[best_any, "total_return"],
                                            "val_sharpe": va1.loc[best_any, "sharpe"],
                                            "val_return": va1.loc[best_any, "total_return"]}
    both_ = tr1[["sharpe", "family"]].join(va1[["sharpe"]], rsuffix="_val").dropna()
    out["corr_train_vs_val_sharpe"] = float(both_.sharpe.corr(both_.sharpe_val))
    out["share_variants_beating_frozen_on_val"] = float((both_.sharpe_val > va1.loc[ref, "sharpe"]).mean())
    good_train = both_[both_.sharpe > tr1.loc[ref, "sharpe"]]
    out["n_variants_beating_frozen_on_train"] = int(len(good_train))
    out["of_those_share_beating_frozen_on_val"] = float((good_train.sharpe_val > va1.loc[ref, "sharpe"]).mean())
    out["of_those_share_with_positive_val_sharpe"] = float((good_train.sharpe_val > 0).mean())
    out["of_those_median_val_sharpe"] = float(good_train.sharpe_val.median())
    (OUT / "selection.json").write_text(json.dumps(out, indent=2, default=float))

    with open(OUT / "selection.md", "w") as fh:
        fh.write("# Selection and deflated Sharpe (generated by research/05_select.py)\n\n")
        fh.write(f"- Rule: {out['selection_rule']}\n- Distinct configurations tried: **{n_tries}**\n")
        fh.write(f"- Selected on train: **{pick}** ({out['family']})\n")
        fh.write(f"- Correlation of train Sharpe with validation Sharpe across all variants: "
                 f"{out['corr_train_vs_val_sharpe']:.2f} (mostly because broken ideas are bad in both)\n")
        fh.write(f"- {out['n_variants_beating_frozen_on_train']} variants beat the frozen rules' Sharpe on train; "
                 f"{out['of_those_share_beating_frozen_on_val']:.0%} of them also beat it on validation, but only "
                 f"{out['of_those_share_with_positive_val_sharpe']:.0%} had a validation Sharpe above zero "
                 f"(median {out['of_those_median_val_sharpe']:.2f})\n\n")
        tab = pd.DataFrame({k: out[k] for k in (pick, ref)}).T
        fh.write(lib.to_md(tab, "{:.3f}"))
        b = out["train_best_without_safeguards"]
        fh.write(f"\n\nBest train Sharpe with no safeguards: {b['variant']} (train {b['train_return']:+.2%}, "
                 f"validation {b['val_return']:+.2%}).\n")

    fig, ax = plt.subplots(figsize=(8.5, 5))
    for fam, g in both_.groupby("family"):
        ax.scatter(g.sharpe, g.sharpe_val, s=22, label=fam, alpha=0.8)
    for name, mk in ((ref, "s"), (pick, "*")):
        ax.scatter(tr1.loc[name, "sharpe"], va1.loc[name, "sharpe"], marker=mk, s=180, ec="black", fc="none",
                   lw=1.5)
        ax.annotate("frozen rules" if name == ref else f"picked: {name}",
                    (tr1.loc[name, "sharpe"], va1.loc[name, "sharpe"]), xytext=(6, 6),
                    textcoords="offset points", fontsize=8)
    ax.axhline(0, color="grey", lw=0.6)
    ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlabel("Train Sharpe 2012-2020 (used to pick)")
    ax.set_ylabel("Validation Sharpe 2021-2023 (used to check)")
    ax.set_title(f"{len(both_)} variants. Bad ideas are bad in both periods, but ideas that shine on train\n"
                 f"mostly land near zero on validation (median {out['of_those_median_val_sharpe']:.2f})", fontsize=9)
    ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "05_train_vs_val.png", dpi=150)
    print(json.dumps(out, indent=2, default=float))


if __name__ == "__main__":
    main()
