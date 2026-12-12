"""One frozen Phase V test campaign. Run exactly once after Lincoln's go-ahead.

Usage: python -m analyst2.phase5
This command never fits a model, changes a threshold, or downloads data.
It refuses to run if results/phase5 already exists.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analyst2.model_pipeline import metrics as classification_metrics
from analyst2.opportunities import FEATURES, build_opportunities, feature_settings
from analyst2.random_filter import ELIGIBLE_SIGNALS, FIRST_SEED, REPETITIONS, random_scores
from common.backtester import run_backtest
from common.config import load_config
from common.data import load_close, load_open, load_universe, load_vix, load_windows
from common.metrics import daily_returns, max_drawdown, sharpe_ratio
from common.spread import SpreadFit, pair_zscore
from common.tests.test_config_frozen import (
    FROZEN_CONFIG_SHA256, FROZEN_FEATURES, FROZEN_MODEL_SHA256,
    FROZEN_THRESHOLD, _digest,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase5"


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    return value


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(_clean(value), indent=2, default=str,
                               allow_nan=False) + "\n", encoding="utf-8")


def verify_frozen_inputs(cfg: dict) -> tuple[object, dict, list[str]]:
    """Refuse a final run unless Lincoln's frozen config and model still match."""
    models = ROOT / "models"
    threshold = json.loads((models / "threshold.json").read_text(encoding="utf-8"))
    features = json.loads((models / "features.json").read_text(encoding="utf-8"))
    model_bytes = (models / "trade_filter.joblib").read_bytes()
    if (_digest(cfg) != FROZEN_CONFIG_SHA256 or
            _digest(threshold) != FROZEN_THRESHOLD or
            _digest(features) != FROZEN_FEATURES or
            hashlib.sha256(model_bytes).hexdigest() != FROZEN_MODEL_SHA256):
        raise ValueError("A frozen Phase IV input changed; final test refused")
    if features["target"] != cfg["label"]["name"] or features["features"] != list(FEATURES):
        raise ValueError("Frozen target or feature order does not match Phase IV code")
    model = joblib.load(models / "trade_filter.joblib")
    return model, threshold, features["features"]


def yearly_breakdown(equity: pd.DataFrame, trades: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Calendar-year portfolio metrics; trades belong to their signal year."""
    start = float(cfg["sizing"]["starting_capital"])
    periods = int(cfg["costs"]["trading_days_per_year"])
    rows = []
    for year, part in equity.groupby(equity.index.year, sort=True):
        eq = part["equity"].astype(float)
        rets = daily_returns(eq, start)
        year_trades = trades.loc[trades.signal_date.dt.year.eq(year)] if len(trades) else trades
        rows.append({"year": int(year), "total_return": float(eq.iloc[-1] / start - 1),
                     "sharpe": sharpe_ratio(rets, periods),
                     "max_drawdown": max_drawdown(eq, start),
                     "executed_trades": int(len(year_trades))})
        start = float(eq.iloc[-1])
    return pd.DataFrame(rows)


def group_breakdown(trades: pd.DataFrame, universe: pd.DataFrame) -> pd.DataFrame:
    """Group trade P&L, not a fictitious portfolio return by ETF group."""
    columns = ["group", "executed_trades", "net_pnl_usd", "win_rate"]
    if trades.empty:
        return pd.DataFrame(columns=columns)
    groups = universe.set_index("ticker")["group"].to_dict()
    frame = trades.copy()
    frame["group"] = [groups[a] if groups[a] == groups[b] else
                      "mixed: " + " + ".join(sorted((groups[a], groups[b])))
                      for a, b in zip(frame.etf1, frame.etf2)]
    return (frame.groupby("group", sort=True)
            .agg(executed_trades=("net_pnl", "size"),
                 net_pnl_usd=("net_pnl", "sum"),
                 win_rate=("net_pnl", lambda x: float((x > 0).mean())))
            .reset_index()[columns])


def classification_breakdown(opps: pd.DataFrame, probs: pd.DataFrame,
                             universe: pd.DataFrame, threshold: float) -> pd.DataFrame:
    frame = opps.loc[opps.method.eq("ml")].merge(probs, on="opp_id", validate="one_to_one")
    groups = universe.set_index("ticker")["group"].to_dict()
    frame["group"] = [groups[a] if groups[a] == groups[b] else
                      "mixed: " + " + ".join(sorted((groups[a], groups[b])))
                      for a, b in zip(frame.etf1, frame.etf2)]
    frame["year"] = frame.signal_date.dt.year
    rows = []
    for (year, group), part in frame.groupby(["year", "group"], sort=True):
        rows.append({"year": int(year), "group": group,
                     **classification_metrics(part.label, part.prob, threshold)})
    return pd.DataFrame(rows)


def random_test_comparison(opps: pd.DataFrame, pairs: pd.DataFrame,
                           close: pd.DataFrame, open_: pd.DataFrame, cfg: dict,
                           model_return: float, model_trades: int,
                           validation_trades: int) -> tuple[pd.DataFrame, dict]:
    """Use Phase IV's count ratio, fixed before seeing test returns."""
    ml = opps.loc[opps.method.eq("ml")]
    if ml.empty or validation_trades <= 0:
        raise ValueError("Cannot count-match an empty test or validation sample")
    eligible = max(0, min(len(ml), round(model_trades * ELIGIBLE_SIGNALS / validation_trades)))
    rows = []
    for seed in range(FIRST_SEED, FIRST_SEED + REPETITIONS):
        if eligible:
            predictions, cutoff = random_scores(ml.opp_id, seed, eligible)
        else:
            predictions = pd.DataFrame({"opp_id": ml.opp_id.to_numpy(),
                                        "prob": np.random.default_rng(seed).random(len(ml))})
            cutoff = 1.0  # Uniform random scores are strictly below 1: match cash.
        trades, _, score = run_backtest(
            pairs, close, open_, cfg, predictions=predictions, threshold=cutoff,
            cost_mult=cfg["costs"]["stress_multipliers"][0],
            splits=("test",), include_test=True,
        )
        rows.append({"seed": seed, "eligible_signals": eligible,
                     "executed_trades": len(trades),
                     "total_return": float(score["total_return"]),
                     "sharpe": float(score["sharpe"]),
                     "beats_model_return": bool(score["total_return"] > model_return)})
    runs = pd.DataFrame(rows)
    summary = {"repetitions": REPETITIONS, "first_seed": FIRST_SEED,
               "eligible_signals_per_run": eligible,
               "count_rule": "round(test_model_trades * 30 / validation_model_trades)",
               "model_test_return": model_return, "model_test_trades": model_trades,
               "mean_executed_trades": float(runs.executed_trades.mean()),
               "min_executed_trades": int(runs.executed_trades.min()),
               "max_executed_trades": int(runs.executed_trades.max()),
               "mean_return": float(runs.total_return.mean()),
               "mean_sharpe": float(runs.sharpe.mean()),
               "share_beating_model_return": float(runs.beats_model_return.mean())}
    return runs, summary


def screener_snapshot(last_window, pairs: pd.DataFrame, close: pd.DataFrame,
                      opportunities: pd.DataFrame, predictions: pd.DataFrame,
                      trades: pd.DataFrame, cfg: dict, universe: pd.DataFrame) -> pd.DataFrame:
    """Saved-data screener at the frozen final close, with no live-data claim."""
    as_of = close.loc[last_window.trading_start:last_window.trading_end].index[-1]
    groups = universe.set_index("ticker")["group"].to_dict()
    predicted = predictions.set_index("opp_id")["prob"].to_dict()
    latest = opportunities.loc[(opportunities.method == "ml") &
                               (opportunities.window_id == last_window.window_id)]
    rows = []
    for pair in pairs.loc[(pairs.window_id == last_window.window_id) &
                          (pairs.method == "ml")].itertuples(index=False):
        fit = SpreadFit(float(pair.alpha), float(pair.beta), float(pair.spread_mean),
                        float(pair.spread_std), 0)
        dates = close.loc[last_window.formation_start:as_of].index
        z = pair_zscore(close.loc[dates, pair.etf1], close.loc[dates, pair.etf2], fit)
        current_z = float(z.iloc[-1])
        pair_opps = latest.loc[(latest.etf1 == pair.etf1) & (latest.etf2 == pair.etf2)]
        last_signal = pair_opps.sort_values("signal_date").iloc[-1] if len(pair_opps) else None
        active_excursion = (last_signal is not None and
                            abs(current_z) > cfg["signals"]["entry_z"] and
                            z.loc[last_signal.signal_date:as_of].abs().gt(cfg["signals"]["entry_z"]).all())
        probability = (float(predicted[last_signal.opp_id])
                       if active_excursion and last_signal.opp_id in predicted else None)
        pair_trades = trades.loc[(trades.window_id == last_window.window_id) &
                                 (trades.etf1 == pair.etf1) & (trades.etf2 == pair.etf2)]
        status = "closed" if pair_trades.exit_date.eq(as_of).any() else "watching"
        group = groups[pair.etf1] if groups[pair.etf1] == groups[pair.etf2] else "mixed"
        rows.append({"as_of_date": as_of.date().isoformat(),
                     "window_id": last_window.window_id, "etf1": pair.etf1,
                     "etf2": pair.etf2, "group": group,
                     "zscore": current_z, "half_life": float(pair.half_life),
                     "stretched": abs(current_z) > cfg["signals"]["entry_z"],
                     "last_signal_date": (last_signal.signal_date.date().isoformat()
                                          if active_excursion else None),
                     "probability_converges": probability,
                     "status": status, "entry_available": False,
                     "frozen_snapshot": True})
    return pd.DataFrame(rows).sort_values(["etf1", "etf2"]).reset_index(drop=True)


def _save_shap(model, features: list[str], test_ml: pd.DataFrame, output: Path,
               sample_max: int) -> None:
    import shap

    sample = test_ml.sample(n=min(sample_max, len(test_ml)), random_state=42)
    transformed = model[:-1].transform(sample[features].astype(float))
    values = shap.TreeExplainer(model[-1])(transformed).values
    importance = pd.DataFrame({"feature": features,
                               "mean_absolute_shap": np.abs(values).mean(axis=0)})
    importance.sort_values("mean_absolute_shap", ascending=False).to_csv(
        output / "shap_importance.csv", index=False)

    ordered = importance.sort_values("mean_absolute_shap")
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(ordered.feature, ordered.mean_absolute_shap, color="#246b91")
    ax.set_xlabel("Mean |SHAP value| (log-odds) on test opportunities")
    ax.set_title("Frozen trade-filter feature influence")
    fig.tight_layout()
    fig.savefig(output / "shap_importance.png", dpi=160)
    plt.close(fig)

    order = np.argsort(np.abs(values).mean(axis=0))[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    for rank, j in enumerate(order):
        jitter = np.random.default_rng(42 + int(j)).normal(0, 0.09, len(values))
        ax.scatter(values[:, j], rank + jitter, s=10, alpha=0.55,
                   c=transformed[:, j], cmap="coolwarm")
    ax.set_yticks(range(len(features)), [features[j] for j in order])
    ax.invert_yaxis()
    ax.axvline(0, color="black", linewidth=0.7)
    ax.set_xlabel("SHAP value (log-odds); colour shows feature value")
    ax.set_title("Test opportunity SHAP distribution")
    fig.tight_layout()
    fig.savefig(output / "shap_distribution.png", dpi=160)
    plt.close(fig)


def _save_equity_chart(equities: dict, output: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    for name, equity in equities.items():
        ax.plot(equity.index, equity.equity, label=name)
    ax.set_ylabel("Account value (USD)")
    ax.set_title("Frozen final-test equity curves, 1× costs")
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    fig.savefig(output / "equity_curves.png", dpi=160)
    plt.close(fig)


def run() -> dict:
    if OUTPUT.exists():
        raise FileExistsError("results/phase5 already exists; the final test cannot be rerun")
    cfg = load_config()
    model, threshold_data, features = verify_frozen_inputs(cfg)
    threshold = float(threshold_data["threshold"])
    windows = load_windows()
    test_windows = windows.loc[windows.split.eq("test")].sort_values("trading_start")
    if test_windows.empty:
        raise ValueError("No final-test windows")
    close, open_, vix = load_close(), load_open(), load_vix()
    universe = load_universe()
    selected = pd.read_csv(ROOT / "results" / "pairs" / "selected_pairs.csv")
    test_pairs = selected.loc[selected.window_id.isin(test_windows.window_id)]
    opportunities = build_opportunities(test_pairs, close, vix, windows, cfg, include_test=True)
    if opportunities.empty or not opportunities.split.eq("test").all():
        raise ValueError("Final opportunities do not match test windows")
    test_ml = opportunities.loc[opportunities.method.eq("ml")]
    if test_ml.empty:
        raise ValueError("No selected-pair test opportunities for the frozen model")
    finite = np.isfinite(test_ml[features].to_numpy(dtype=float)).all(axis=1)
    if not finite.all():
        raise ValueError("Frozen model has non-finite test features; no silent imputation")
    predictions = pd.DataFrame({"opp_id": test_ml.opp_id.to_numpy(),
                                "prob": model.predict_proba(test_ml[features].astype(float))[:, 1]})

    names = ("cash", "distance", "coint", "ml_nofilter", "ml_filtered")
    multipliers = tuple(cfg["costs"]["stress_multipliers"])
    frames: dict[tuple[str, float], tuple[pd.DataFrame, pd.DataFrame, dict]] = {}
    summary_rows = []
    for multiplier in multipliers:
        for name in names:
            method = {"distance": "distance", "coint": "coint",
                      "ml_nofilter": "ml", "ml_filtered": "ml"}.get(name)
            pair_frame = test_pairs.loc[test_pairs.method.eq(method)] if method else test_pairs.iloc[:0]
            use_model = name == "ml_filtered"
            trades, equity, score = run_backtest(
                pair_frame, close, open_, cfg,
                predictions=predictions if use_model else None,
                threshold=threshold if use_model else None,
                cost_mult=multiplier, splits=("test",), include_test=True,
            )
            frames[(name, multiplier)] = (trades, equity, score)
            summary_rows.append({"strategy": name, "cost_mult": multiplier, **score})

    base_mult = multipliers[0]
    filtered_trades, _, filtered_score = frames[("ml_filtered", base_mult)]
    validation = json.loads((ROOT / "results" / "phase4" / "validation_summary.json").read_text())
    random_runs, random_summary = random_test_comparison(
        opportunities, test_pairs.loc[test_pairs.method.eq("ml")], close, open_, cfg,
        float(filtered_score["total_return"]), len(filtered_trades),
        int(validation["validation_filtered"]["n_trades"]),
    )
    last_window = test_windows.iloc[-1]
    screener = screener_snapshot(last_window, test_pairs, close, opportunities,
                                 predictions, filtered_trades, cfg, universe)
    overall_classification = classification_metrics(
        test_ml.label, predictions.prob, threshold)
    class_by_year_group = classification_breakdown(
        opportunities, predictions, universe, threshold)

    # Everything above is the single frozen evaluation campaign. Persist its
    # full ledger before making presentation charts; charts can be repaired
    # from saved test outputs without rerunning the backtester.
    OUTPUT.mkdir(parents=True, exist_ok=False)
    opportunities.to_parquet(OUTPUT / "opportunities.parquet", index=False)
    predictions.to_parquet(OUTPUT / "predictions.parquet", index=False)
    random_runs.to_csv(OUTPUT / "random_filter_runs.csv", index=False)
    _write_json(OUTPUT / "random_filter_summary.json", random_summary)
    pd.DataFrame(summary_rows).to_csv(OUTPUT / "strategy_summary.csv", index=False)
    class_by_year_group.to_csv(OUTPUT / "classification_by_year_group.csv", index=False)
    _write_json(OUTPUT / "classification_metrics.json", overall_classification)
    screener.to_csv(OUTPUT / "screener.csv", index=False)
    for (name, multiplier), (trades, equity, score) in frames.items():
        directory = OUTPUT / f"{name}_{multiplier:g}x"
        directory.mkdir()
        trades.to_parquet(directory / "trades.parquet", index=False)
        equity.to_parquet(directory / "equity.parquet")
        _write_json(directory / "metrics.json", score)
        if multiplier == base_mult:
            yearly_breakdown(equity, trades, cfg).to_csv(
                OUTPUT / f"{name}_by_year.csv", index=False)
            group_breakdown(trades, universe).to_csv(
                OUTPUT / f"{name}_by_group.csv", index=False)
    _write_json(OUTPUT / "manifest.json", {
        "status": "final_test_completed", "one_campaign": True,
        "test_start": str(test_windows.trading_start.min().date()),
        "test_end": str(test_windows.trading_end.max().date()),
        "frozen_config_digest": FROZEN_CONFIG_SHA256,
        "frozen_model_sha256": FROZEN_MODEL_SHA256,
        "threshold": threshold, "model": threshold_data["model"],
        "n_test_opportunities": len(opportunities),
        "n_ml_test_opportunities": len(test_ml),
        "shap_sample_max": int(json.loads((ROOT / "analyst2" / "model_config.json").read_text())["shap_sample_max"]),
        "source_data_version": (ROOT / "data" / "processed" / "DATA_VERSION.txt").read_text(encoding="utf-8"),
    })
    _save_equity_chart({name: frames[(name, base_mult)][1] for name in names}, OUTPUT)
    sample_max = int(json.loads((ROOT / "analyst2" / "model_config.json").read_text())["shap_sample_max"])
    _save_shap(model, features, test_ml, OUTPUT, sample_max)
    return {"filtered": filtered_score, "random": random_summary,
            "classification": overall_classification,
            "n_test_opportunities": len(opportunities)}


if __name__ == "__main__":
    result = run()
    print(json.dumps(_clean(result), indent=2, default=str))
