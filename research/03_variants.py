"""Step 3: one idea at a time, against the frozen rules (train 2012-2020 and validation 2021-2023 only).

Each variant changes ONE thing (combos are marked and were chosen after the first pass, so their
validation numbers are optimistic). Each runs through research/engine.py on:
  - the PCA+OPTICS pairs (the strategy we present), train and validation, at 1x and 2x costs
  - the cointegration-only pairs (a much bigger sample), train and validation, at 1x costs, as a
    robustness check: a real improvement should not fall apart on a different pair set.
Every run is appended to out/variant_log.csv (stage "variants"); a tidy table goes to out/variants.csv.

Run from the repo root:  python research/03_variants.py            (about 10 minutes)
                         python research/03_variants.py Kalman     (re-run variants whose name contains a word)
"""
import sys

import lib
from lib import (OUT, both, gap_filter, pf_beta, pf_diff_group, pf_halflife, pf_min_std, pf_pvalue,
                 recheck_filter, trend_filter, vix_filter, zcap)

import pandas as pd

# family -> {variant name: spec}
FAMILIES = {
    "reference": {"frozen rules (reference)": {}},
    "trade rules": {
        "don't enter if |z| > 3": {"filter": zcap(3.0)},
        "timeout = 2 x half-life": {"hold_halflife_k": 2},
        "timeout = 3 x half-life": {"hold_halflife_k": 3},
    },
    "cost-aware entry": {
        "gap >= 1x costs": {"filter": gap_filter(1)},
        "gap >= 3x costs": {"filter": gap_filter(3)},
        "gap >= 5x costs": {"filter": gap_filter(5)},
        "gap >= 10x costs": {"filter": gap_filter(10)},
    },
    "pair selection": {
        "no near-twins: spread std >= 0.5%": {"pairs": pf_min_std(0.005)},
        "no near-twins: spread std >= 1%": {"pairs": pf_min_std(0.01)},
        "half-life 5-30 days": {"pairs": pf_halflife(5, 30)},
        "stronger cointegration: p < 0.01": {"pairs": pf_pvalue(0.01)},
        "different-group pairs only": {"pairs": pf_diff_group()},
        "mid-window re-check (120d half-life <= 60)": {"filter": recheck_filter(120, 60)},
    },
    "hedging and sizing": {
        "beta-weighted legs": {"sizing": "beta"},
        "volatility-scaled legs": {"sizing": "vol", "target_std": 0.01},
        "beta between 0.5 and 2 only": {"pairs": pf_beta(0.5, 2.0)},
        "rolling 60d hedge ratio": {"hedge": "rolling", "lookback": 60},
        "rolling 120d hedge ratio": {"hedge": "rolling", "lookback": 120},
        "Kalman hedge ratio (delta 1e-5)": {"hedge": "kalman", "delta": 1e-5},
        "Kalman hedge ratio (delta 1e-4)": {"hedge": "kalman", "delta": 1e-4},
        "Kalman hedge ratio (delta 1e-6)": {"hedge": "kalman", "delta": 1e-6},
        "Kalman hedge + beta legs": {"hedge": "kalman", "delta": 1e-5, "sizing": "beta"},
    },
    "regime filters": {
        "skip when VIX > 25": {"filter": vix_filter(25)},
        "skip when VIX > 30": {"filter": vix_filter(30)},
        "skip when |SPY 20d move| > 5%": {"filter": trend_filter(0.05)},
    },
    "combos (chosen after first pass)": {
        "gap >= 5x + half-life 5-30": {"filter": gap_filter(5), "pairs": pf_halflife(5, 30)},
        "gap >= 10x + |z| <= 3": {"filter": both(gap_filter(10), zcap(3.0))},
    },
}
NO_COINT = {"Kalman hedge ratio (delta 1e-4)", "Kalman hedge ratio (delta 1e-6)"}  # ML-only sensitivity runs


def main(only):
    if not only:
        lib.reset_log("variants")
    rows = []
    for family, variants in FAMILIES.items():
        for name, spec in variants.items():
            if only and not any(w in name for w in only):
                continue
            for method in ("ml", "coint"):
                if method == "coint" and name in NO_COINT:
                    continue
                for split in ("train", "val"):
                    for k in ((1.0, 2.0) if method == "ml" else (1.0,)):
                        r, _, _ = lib.run_logged(name, family, spec, method, split, k, stage="variants")
                        rows.append(r)
            print(f"done: {family} / {name}", flush=True)
    df = pd.DataFrame(rows)
    path = OUT / "variants.csv"
    if only and path.exists():
        old = pd.read_csv(path)
        df = pd.concat([old[~old.variant.isin(df.variant)], df])
    df.to_csv(path, index=False)

    t = df[df.method == "ml"].pivot_table(index=["family", "variant"], columns=["split", "cost_mult"],
                                          values="total_return", sort=False) * 100
    t.columns = [f"ML {a} {b:g}x %" for a, b in t.columns]
    n = df[(df.method == "ml") & (df.cost_mult == 1)].pivot_table(index=["family", "variant"], columns="split",
                                                                    values="n_trades", sort=False)
    n.columns = [f"ML {c} trades" for c in n.columns]
    s = df[(df.method == "ml") & (df.cost_mult == 1)].pivot_table(index=["family", "variant"], columns="split",
                                                                    values="sharpe", sort=False)
    s.columns = [f"ML {c} Sharpe" for c in s.columns]
    c = df[df.method == "coint"].pivot_table(index=["family", "variant"], columns="split",
                                             values="total_return", sort=False) * 100
    c.columns = [f"Coint {x} 1x %" for x in c.columns]
    table = t.join(s).join(n).join(c)
    table.to_csv(OUT / "variants_table.csv")
    with open(OUT / "variants_table.md", "w") as fh:
        fh.write("# Variant results (generated by research/03_variants.py; train and validation only)\n\n")
        fh.write(lib.to_md(table))
    print(table.round(2).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
