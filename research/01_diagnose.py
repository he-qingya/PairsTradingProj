"""Step 1: where does the edge die? (train 2012-2020 and validation 2021-2023 only)

1. Replays every 2-sigma signal on its own (no portfolio limits), with the frozen rules and costs,
   for equal-dollar legs (frozen rule) and beta-weighted legs. Checked against the official
   backtester: trades the official ML-pairs baseline took match to the cent.
2. Splits the result into gross P&L (before costs) and net P&L (after costs): if gross is ~0 the
   signal has no edge; if gross > 0 but net < 0, costs are the problem.
3. Breaks it down by exit reason, gap size versus costs, half-life, |z| at entry, VIX, group, year.
4. Tests simple entry rules per signal, with standard errors (out/filter_stats.csv).

Run from the repo root:  python research/01_diagnose.py
"""
import lib  # noqa: F401  (sets the path, loads data)
from lib import FIG, OUT, cfg, close, open_, pairs

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common.data import load_universe  # noqa: E402

N = cfg["sizing"]["leg_notional"]
TC = cfg["costs"]["transaction_cost_rate"]
BD = cfg["costs"]["borrow_fee_annual"] / cfg["costs"]["trading_days_per_year"]


def outcomes() -> pd.DataFrame:
    opps = pd.read_parquet(lib.ROOT / "results" / "opportunities.parquet")
    assert set(opps.split) <= {"train", "val"}, "research must not read test opportunities"
    opps = opps.merge(pairs[["window_id", "method", "etf1", "etf2", "beta", "coint_pvalue", "n_crossings"]],
                      on=["window_id", "method", "etf1", "etf2"], how="left")
    uni = load_universe().set_index("ticker")["group"]
    opps["group1"], opps["group2"] = opps.etf1.map(uni), opps.etf2.map(uni)
    idx = close.index
    rows = []
    for r in opps.itertuples():
        ei = idx.get_loc(r.signal_date) + 1           # fill at the next open
        xi = idx.get_loc(r.exit_date)                 # exit fill day (from the shared first_exit)
        c1, c2 = close.columns.get_loc(r.etf1), close.columns.get_loc(r.etf2)
        e1, e2 = open_.iat[ei, c1], open_.iat[ei, c2]
        if r.exit_reason == "window_end":
            x1, x2, bdays = close.iat[xi, c1], close.iat[xi, c2], slice(ei, xi + 1)
        else:
            x1, x2, bdays = open_.iat[xi, c1], open_.iat[xi, c2], slice(ei, xi)
        h1, h2 = close.iloc[bdays, c1].to_numpy(), close.iloc[bdays, c2].to_numpy()
        out = {"opp_id": r.opp_id, "hold": xi - ei}
        b = abs(r.beta)
        for tag, n1, n2 in [("eq", N, N), ("bw", 2 * N / (1 + b), 2 * N * b / (1 + b))]:
            sh1, sh2 = r.direction * n1 / e1, -r.direction * n2 / e2
            gross = sh1 * (x1 - e1) + sh2 * (x2 - e2)
            tcost = TC * (n1 + n2) + TC * (abs(sh1) * x1 + abs(sh2) * x2)
            short_val = (abs(sh1) * h1 if sh1 < 0 else 0 * h1) + (abs(sh2) * h2 if sh2 < 0 else 0 * h2)
            borrow = BD * float(np.sum(short_val))
            out.update({f"gross_{tag}": gross, f"tcost_{tag}": tcost, f"borrow_{tag}": borrow,
                        f"net_{tag}": gross - tcost - borrow})
        rows.append(out)
    res = opps.merge(pd.DataFrame(rows), on="opp_id")
    res["expected_gap_usd"] = (res.z.abs() - cfg["signals"]["exit_z"]) * res.spread_std * N
    res["net_2x"] = res.net_eq - res.tcost_eq - res.borrow_eq
    res["year"] = pd.to_datetime(res.signal_date).dt.year
    return res


def check_against_backtester(res):
    t = pd.concat([pd.read_parquet(lib.ROOT / f"results/baselines/ml_nofilter_{s}_1x/trades.parquet")
                   for s in ("train", "val")])
    m = t.merge(res, on="opp_id")
    gap = float((m.net_pnl - m.net_eq).abs().max())
    assert len(m) == len(t) and gap < 1e-6, gap
    return len(m), gap


def agg(g):
    return pd.Series({"n": len(g), "gross_usd": g.gross_eq.mean(), "fees_usd": g.tcost_eq.mean(),
                      "borrow_usd": g.borrow_eq.mean(), "net_usd": g.net_eq.mean(),
                      "net_beta_legs_usd": g.net_bw.mean(), "win_rate": (g.net_eq > 0).mean(),
                      "converge": (g.exit_reason == "converge").mean(), "stop": (g.exit_reason == "stop").mean(),
                      "timeout": (g.exit_reason == "timeout").mean()})


RULES = {
    "all signals (frozen rules)": lambda x: x.index == x.index,
    "cost-aware gap >= 3x costs": lambda x: x.expected_gap_usd >= 3 * lib.RT,
    "cost-aware gap >= 5x costs": lambda x: x.expected_gap_usd >= 5 * lib.RT,
    "cost-aware gap >= 10x costs": lambda x: x.expected_gap_usd >= 10 * lib.RT,
    "spread std >= 0.5% (no near-twins)": lambda x: x.spread_std >= 0.005,
    "spread std >= 1%": lambda x: x.spread_std >= 0.01,
    "half-life 5-30 days": lambda x: x.half_life.between(5, 30),
    "coint p-value < 0.01": lambda x: x.coint_pvalue < 0.01,
    "|z| <= 3 at entry": lambda x: x.z.abs() <= 3,
    "VIX <= 25": lambda x: x.vix <= 25,
    "|SPY 20d move| <= 5%": lambda x: x.spy_return_20d.abs() <= 0.05,
    "different-group pairs only": lambda x: x.same_group == 0,
    "60d correlation < 0.95": lambda x: x.corr_60d < 0.95,
}


def main():
    res = outcomes()
    res["exit"] = res.exit_reason
    n, gap = check_against_backtester(res)
    print(f"Check: {n} official ML-baseline trades reproduced, largest difference ${gap:.2e}")
    res.drop(columns="exit").to_parquet(OUT / "outcomes.parquet")

    tables = {
        "by_method": ["method", "split"],
        "by_exit": ["method", "split", "exit"],
        "by_year": ["method", "year"],
    }
    res["gap_vs_cost"] = pd.cut(res.expected_gap_usd / lib.RT, [0, 1, 3, 5, 10, 20, 1e9],
                                labels=["<1x", "1-3x", "3-5x", "5-10x", "10-20x", ">20x"])
    res["half_life_bucket"] = pd.cut(res.half_life, [0, 5, 10, 20, 60])
    res["abs_z_bucket"] = pd.cut(res.z.abs(), [2, 2.25, 2.5, 3, 99])
    res["vix_bucket"] = pd.cut(res.vix, [0, 15, 20, 25, 30, 100])
    res["beta_bucket"] = pd.cut(res.beta, [0, 0.6, 0.9, 1.1, 1.5, 99])
    res["group"] = np.where(res.same_group == 1, res.group1, "different groups")
    for c in ["gap_vs_cost", "half_life_bucket", "abs_z_bucket", "vix_bucket", "beta_bucket", "group"]:
        tables[f"by_{c}"] = ["method", "split", c]
    with open(OUT / "diagnosis.md", "w") as fh:
        fh.write("# Diagnosis tables (generated by research/01_diagnose.py; train and validation only)\n\n"
                 "USD per signal, one USD 1,000 leg each side, no portfolio limits. net = gross - fees - borrow.\n")
        for name, keys in tables.items():
            t = res.groupby(keys, observed=True).apply(agg, include_groups=False).round(3)
            t.to_csv(OUT / f"diagnosis_{name}.csv")
            fh.write(f"\n## {name}\n\n" + lib.to_md(t) + "\n")

    rows = []
    for method in ["ml", "coint", "distance"]:
        for name, f in RULES.items():
            for split in ["train", "val"]:
                x = res[(res.method == method) & (res.split == split)]
                x = x[f(x)]
                se = x.net_eq.std() / np.sqrt(len(x)) if len(x) > 1 else np.nan
                rows.append({"method": method, "rule": name, "split": split, "n": len(x),
                             "mean_net_usd": x.net_eq.mean(), "se": se, "t_stat": x.net_eq.mean() / se,
                             "mean_net_usd_2x_costs": x.net_2x.mean(), "mean_gross_usd": x.gross_eq.mean(),
                             "converge": (x.exit_reason == "converge").mean(),
                             "stop": (x.exit_reason == "stop").mean()})
    pd.DataFrame(rows).to_csv(OUT / "filter_stats.csv", index=False)

    # ---- figures
    m = res.groupby(["method", "split"]).agg(gross=("gross_eq", "mean"), fees=("tcost_eq", "mean"),
                                             borrow=("borrow_eq", "mean"), net=("net_eq", "mean"))
    labels = {"ml": "PCA+OPTICS pairs", "coint": "Cointegration only", "distance": "Distance"}
    fig, ax = plt.subplots(figsize=(9, 4))
    xs = np.arange(len(m))
    ax.bar(xs - 0.3, m.gross, 0.2, label="Gross P&L (before costs)", color="#4c78a8")
    ax.bar(xs - 0.1, -m.fees, 0.2, label="Trading fees", color="#e45756")
    ax.bar(xs + 0.1, -m.borrow, 0.2, label="Borrow fee", color="#f58518")
    ax.bar(xs + 0.3, m.net, 0.2, label="Net P&L", color="#54a24b")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(xs, [f"{labels[a]}\n{b}" for a, b in m.index], fontsize=8)
    ax.set_ylabel("USD per trade (USD 1,000 each leg)")
    ax.set_title("Before costs the edge is a few dollars per trade at best; fees and borrow take about USD 2.50")
    ax.legend(fontsize=8, ncol=2)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "01_gross_vs_net.png", dpi=150)

    ml = res[res.method == "ml"]
    g = ml.groupby(["gap_vs_cost", "split"], observed=True).net_eq.mean().unstack()
    fig, ax = plt.subplots(figsize=(7, 3.6))
    g.plot.bar(ax=ax, color=["#4c78a8", "#f58518"], rot=0)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("Expected gap to capture, as a multiple of the USD 2 round-trip fee")
    ax.set_ylabel("Average net USD per trade")
    ax.set_title("PCA+OPTICS pairs: small-gap trades lose, big-gap trades make money")
    ax.legend(["Train 2012-20", "Validation 2021-23"], fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "01_net_by_gap.png", dpi=150)

    e = ml.groupby(["exit_reason"]).agg(n=("net_eq", "size"), net=("net_eq", "mean"))
    e["total"] = e.n * e.net
    fig, ax = plt.subplots(figsize=(7, 3.4))
    bars = ax.bar(e.index, e.total, color=["#54a24b", "#e45756", "#bab0ac", "#9d755d"])
    ax.bar_label(bars, labels=[f"{int(n)} trades\n{v:+.1f} USD each" for n, v in zip(e.n, e.net)], fontsize=8)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_ylabel("Total net USD (train + validation)")
    ax.set_title("Stops outnumber convergences and wipe out their gains")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "01_exits.png", dpi=150)
    print("Saved out/outcomes.parquet, diagnosis tables, filter_stats.csv and figures/01_*.png")


if __name__ == "__main__":
    main()
