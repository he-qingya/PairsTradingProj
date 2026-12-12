"""Run the Phase IV trade-filter experiment on train and validation only.

Usage: python -m analyst2.phase4
The 2024+ final test is deliberately inaccessible from this command.
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from analyst2.audit_dataset import audit_opportunities
from analyst2.model_pipeline import candidates, metrics as classification_metrics
from analyst2.opportunities import FEATURES, build_opportunities, feature_settings
from analyst2.portfolio_evaluation import compare_thresholds
from common.backtester import run_backtest
from common.config import load_config
from common.data import load_close, load_open, load_universe, load_vix, load_windows


ROOT = Path(__file__).resolve().parents[1]


def _json(path: Path, data) -> None:
    def clean(value):
        if isinstance(value, dict):
            return {str(key): clean(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [clean(item) for item in value]
        if isinstance(value, (float, np.floating)):
            return float(value) if np.isfinite(value) else None
        if isinstance(value, np.integer):
            return int(value)
        return value

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean(data), indent=2, default=str, allow_nan=False) + "\n", encoding="utf-8")


def _shap_chart(pipeline, training: pd.DataFrame, validation: pd.DataFrame, output: Path,
                sample_max: int) -> None:
    """Explain the chosen fitted model on validation signals, with training background."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shap

    training = training.sample(n=min(sample_max, len(training)), random_state=42)
    validation = validation.sample(n=min(sample_max, len(validation)), random_state=42)
    transformer, estimator = pipeline[:-1], pipeline[-1]
    background = transformer.transform(training[list(FEATURES)].astype(float))
    shown = transformer.transform(validation[list(FEATURES)].astype(float))
    if estimator.__class__.__name__ == "LogisticRegression":
        values = shap.LinearExplainer(estimator, background)(shown).values
    else:
        values = shap.TreeExplainer(estimator)(shown).values
    importance = pd.DataFrame({"feature": FEATURES,
                               "mean_absolute_shap": np.abs(values).mean(axis=0)})
    importance = importance.sort_values("mean_absolute_shap", ascending=False)
    importance.to_csv(output / "shap_importance.csv", index=False)
    chart = importance.sort_values("mean_absolute_shap")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(chart.feature, chart.mean_absolute_shap, color="#246b91")
    ax.set_xlabel("Mean |SHAP value| (log-odds) on validation opportunities")
    ax.set_title("Trade-filter feature influence (association, not causation)")
    fig.tight_layout()
    fig.savefig(output / "shap_importance.png", dpi=160)
    plt.close(fig)


def run() -> dict:
    cfg = load_config()
    model_cfg = json.loads((ROOT / "analyst2" / "model_config.json").read_text(encoding="utf-8"))
    windows = load_windows()
    allowed = windows.loc[windows.split.isin(("train", "val"))]
    cutoff = allowed.trading_end.max()
    close = load_close().loc[:cutoff]
    open_ = load_open().loc[:cutoff]
    vix = load_vix().loc[lambda f: f.date.le(cutoff)]
    universe = load_universe()
    pairs = pd.read_csv(ROOT / "results" / "pairs" / "selected_pairs.csv")
    pairs = pairs[pairs.window_id.isin(allowed.window_id)].copy()
    output = ROOT / "results" / "phase4"
    output.mkdir(parents=True, exist_ok=True)

    opportunities = build_opportunities(pairs, close, vix, windows, cfg)
    report = audit_opportunities(opportunities, universe, cfg)
    opportunities.to_parquet(ROOT / "results" / "opportunities.parquet", index=False)
    _json(output / "dataset_audit.json", report)

    # The pair selector, not a baseline, supplies training signals. Every
    # candidate receives exactly the same completed and finite examples.
    ml = opportunities[opportunities.method.eq("ml")].copy()
    finite = np.isfinite(ml[list(FEATURES)].to_numpy(dtype=float)).all(axis=1)
    ml = ml.loc[finite]
    train_end = pd.Timestamp(cfg["windows"]["splits"]["train"][1])
    val_end = pd.Timestamp(cfg["windows"]["splits"]["val"][1])
    train = ml.loc[ml.split.eq("train") & ml.exit_date.le(train_end)]
    val = ml.loc[ml.split.eq("val") & ml.exit_date.le(val_end)]
    if train.empty or val.empty or train.label.nunique() < 2:
        raise ValueError("Insufficient complete training or validation opportunities")
    X_train, y_train = train[list(FEATURES)].astype(float), train.label.astype(int)
    X_val, y_val = val[list(FEATURES)].astype(float), val.label.astype(int)
    ml_pairs = pairs.loc[pairs.method.eq("ml")]

    def validate(preds: pd.DataFrame, threshold: float, cost_multiplier: float) -> dict:
        trades, _, score = run_backtest(
            ml_pairs, close, open_, cfg, predictions=preds, threshold=threshold,
            cost_mult=cost_multiplier, splits=("val",),
        )
        return {"sharpe": score["sharpe"], "total_return": score["total_return"],
                "max_drawdown": score["max_drawdown"], "trade_count": len(trades)}

    compared = []
    fitted = {}
    sweeps = []
    for name, pipeline in candidates(model_cfg):
        pipeline.fit(X_train, y_train)
        probabilities = pipeline.predict_proba(X_val)[:, 1]
        preds = pd.DataFrame({"opp_id": val.opp_id.to_numpy(), "prob": probabilities})
        selected = compare_thresholds(
            preds, validate, thresholds=tuple(model_cfg["validation_thresholds"]),
            minimum_trades=int(model_cfg["validation_min_trades"]),
            cost_multipliers=(cfg["costs"]["stress_multipliers"][0],),
        )
        for row in selected["validation"]:
            sweeps.append({"model": name, **row})
        chosen = selected["cost_sensitivity"][0] if selected["cost_sensitivity"] else None
        compared.append({
            "model": name,
            **classification_metrics(y_val, probabilities, model_cfg["diagnostic_threshold"]),
            "selected_precision": (classification_metrics(y_val, probabilities, selected["threshold"])["precision"]
                                   if selected["threshold"] is not None else None),
            "threshold": selected["threshold"],
            "validation_sharpe": chosen["sharpe"] if chosen else None,
            "validation_total_return": chosen["total_return"] if chosen else None,
            "validation_trades": chosen["trade_count"] if chosen else 0,
        })
        fitted[name] = pipeline
    comparison = pd.DataFrame(compared)
    comparison.to_csv(output / "model_comparison.csv", index=False)
    pd.DataFrame(sweeps).to_csv(output / "threshold_sweep.csv", index=False)
    eligible = [row for row in compared if row["threshold"] is not None]
    if not eligible:
        raise ValueError("No candidate reached the validation trade-count requirement")
    # Highest after-cost validation Sharpe wins. The Brier score and model name
    # make ties deterministic; they never involve a test window.
    winner = max(eligible, key=lambda row: (row["validation_sharpe"],
                                            -row["brier"], row["model"].startswith("logistic")))
    pipeline = fitted[winner["model"]]
    all_prob = pipeline.predict_proba(ml[list(FEATURES)].astype(float))[:, 1]
    predictions = pd.DataFrame({"opp_id": ml.opp_id.to_numpy(), "prob": all_prob})
    predictions.to_parquet(ROOT / "results" / "predictions.parquet", index=False)
    models_dir = ROOT / "models"
    models_dir.mkdir(exist_ok=True)
    joblib.dump(pipeline, models_dir / "trade_filter.joblib")
    _json(models_dir / "features.json", {"features": FEATURES,
                                        "feature_lookbacks": feature_settings(),
                                        "target": cfg["label"]["name"]})
    _json(models_dir / "threshold.json", {"model": winner["model"],
                                         "threshold": winner["threshold"],
                                         "target": cfg["label"]["name"],
                                         "selected_on": "validation Sharpe after 1x costs"})
    val_preds = predictions[predictions.opp_id.isin(val.opp_id)]
    trades, equity, filtered = run_backtest(
        ml_pairs, close, open_, cfg, predictions=val_preds,
        threshold=winner["threshold"], splits=("val",),
    )
    _, _, unfiltered = run_backtest(ml_pairs, close, open_, cfg, splits=("val",))
    trades.to_parquet(output / "validation_trades.parquet", index=False)
    equity.to_parquet(output / "validation_equity.parquet")
    _shap_chart(pipeline, train, val, output, int(model_cfg["shap_sample_max"]))
    summary = {
        "winner": winner, "n_train": len(train), "n_validation": len(val),
        "validation_filtered": filtered, "validation_unfiltered": unfiltered,
        "cash_total_return": 0.0,
        "beats_unfiltered_return": filtered["total_return"] > unfiltered["total_return"],
        "beats_cash_return": filtered["total_return"] > 0,
        "test_run": False,
    }
    _json(output / "validation_summary.json", summary)
    return summary


if __name__ == "__main__":
    result = run()
    print(json.dumps({k: result[k] for k in ("winner", "n_train", "n_validation",
                                           "beats_unfiltered_return", "beats_cash_return")},
                     indent=2, default=str))
