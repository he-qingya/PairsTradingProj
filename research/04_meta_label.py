"""Step 4: a better ML target. Does predicting "profitable after costs" (meta-labelling) beat predicting
"converges before stop or timeout" (the frozen Phase IV label)?

Trained on train opportunities (2012-2020) only, scored on validation (2021-2023) only. Settings are
fixed in this file before running (no tuning on validation). The frozen Phase IV model is NOT touched;
its saved validation scores (results/predictions.parquet) are read for comparison only.

Models:
  frozen   Phase IV XGBoost (target: converge), saved scores, threshold 0.30
  M1       XGBoost, target converge, research features
  M2       XGBoost, target net P&L > 0 after costs (meta-label), research features
  M3       as M2, but trained on PCA+OPTICS AND cointegration-only train signals (20x more rows)
  M4       logistic regression, target net P&L > 0, research features
Research features = the 10 frozen features + |z|, expected gap in USD, beta, coint p-value, crossings.

Each model is judged on validation by (a) ROC-AUC against "profitable after costs", (b) the average
net USD of the top third of signals by score, and (c) a portfolio backtest at a threshold fixed in
advance, against 50 count-matched random filters (the same check Phase IV/V used).

Run from the repo root:  python research/04_meta_label.py
"""
import json

import lib
from lib import OUT

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

FROZEN_FEATURES = json.loads((lib.ROOT / "models" / "features.json").read_text())
FROZEN_FEATURES = FROZEN_FEATURES["features"] if isinstance(FROZEN_FEATURES, dict) else FROZEN_FEATURES
EXTRA = ["abs_z", "expected_gap_usd", "beta", "coint_pvalue", "n_crossings"]
XGB = dict(n_estimators=200, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
           random_state=0, n_jobs=1, eval_metric="logloss")
N_RANDOM = 50


def main():
    lib.reset_log("meta")
    r = pd.read_parquet(OUT / "outcomes.parquet")
    r["abs_z"] = r.z.abs()
    r["profitable"] = (r.net_eq > 0).astype(int)
    feats = list(FROZEN_FEATURES) + EXTRA
    tr_ml = r[(r.method == "ml") & (r.split == "train")]
    tr_all = r[(r.method.isin(["ml", "coint"])) & (r.split == "train")]
    va = r[(r.method == "ml") & (r.split == "val")].copy()

    frozen = pd.read_parquet(lib.ROOT / "results" / "predictions.parquet")
    va = va.merge(frozen.rename(columns={"prob": "score_frozen"}), on="opp_id", how="left")
    specs = {
        "M1 XGB, target converge": (XGBClassifier(**XGB), tr_ml, "label", 0.30),
        "M2 XGB, target profitable (meta-label)": (XGBClassifier(**XGB), tr_ml, "profitable", 0.50),
        "M3 XGB, profitable, trained on ML + coint": (XGBClassifier(**XGB), tr_all, "profitable", 0.50),
        "M4 logistic, target profitable": (make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)),
                                           tr_ml, "profitable", 0.50),
    }
    thresholds = {"frozen Phase IV model": ("score_frozen", 0.30)}
    for name, (model, data, target, thr) in specs.items():
        model.fit(data[feats], data[target])
        va[f"score_{name[:2]}"] = model.predict_proba(va[feats])[:, 1]
        thresholds[name] = (f"score_{name[:2]}", thr)

    rows = []
    for name, (col, thr) in thresholds.items():
        s = va[col]
        top = va[s >= s.quantile(2 / 3)]
        preds = va[["opp_id"]].assign(prob=s.values)
        row, trades, _ = lib.run_logged(name, "ml filter", {}, "ml", "val", stage="meta",
                                        predictions=preds, threshold=thr)
        # count-matched random filters: same number of eligible signals as the model passes
        k = int((s >= thr).sum())
        rng = np.random.default_rng(20261212)
        rand = []
        for i in range(N_RANDOM):
            rp = va[["opp_id"]].assign(prob=0.0)
            rp.loc[rng.choice(len(va), size=min(k, len(va)), replace=False), "prob"] = 1.0
            rr, _, _ = lib.run_logged(f"random filter for {name}", "random control", {}, "ml", "val",
                                      stage="meta", predictions=rp, threshold=0.5)
            rand.append(rr["total_return"])
        rand = np.array(rand)
        rows.append({"model": name, "threshold": thr,
                     "val_auc_profitable": roc_auc_score(va.profitable, s),
                     "val_auc_converge": roc_auc_score(va.label, s),
                     "top_third_mean_net_usd": top.net_eq.mean(), "all_signals_mean_net_usd": va.net_eq.mean(),
                     "val_return": row["total_return"], "val_sharpe": row["sharpe"], "val_trades": row["n_trades"],
                     "random_mean_return": rand.mean(), "share_random_beating_model": (rand > row["total_return"]).mean()})
        print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "meta_label.csv", index=False)
    with open(OUT / "meta_label.md", "w") as fh:
        fh.write("# ML target comparison on validation (generated by research/04_meta_label.py)\n\n")
        fh.write(lib.to_md(df.set_index("model"), "{:.3f}"))


if __name__ == "__main__":
    main()
