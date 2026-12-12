"""Validation-only random-score comparison for the saved Phase IV model.

Run with ``python -m analyst2.random_filter``. This never fits a model and
never includes a test window. The same shared backtester applies all costs,
capacity, stop and next-open rules.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from common.backtester import run_backtest
from common.config import load_config
from common.data import load_close, load_open


ROOT = Path(__file__).resolve().parents[1]
REPETITIONS = 200
FIRST_SEED = 20261212
ELIGIBLE_SIGNALS = 30  # Count-only pilot: about 27 executed trades, like the model.


def random_scores(opp_ids: pd.Series, seed: int, eligible_signals: int = ELIGIBLE_SIGNALS):
    """Give every signal a score and keep exactly the top ``eligible_signals``."""
    if not 0 < eligible_signals <= len(opp_ids) or opp_ids.duplicated().any():
        raise ValueError("Need unique IDs and a valid eligible-signal count")
    scores = np.random.default_rng(seed).random(len(opp_ids))
    cutoff = float(np.partition(scores, len(scores) - eligible_signals)[len(scores) - eligible_signals])
    threshold = float(np.nextafter(cutoff, -np.inf))
    predictions = pd.DataFrame({"opp_id": opp_ids.to_numpy(), "prob": scores})
    return predictions, threshold


def compare_random_filters(opportunities: pd.DataFrame, pairs: pd.DataFrame,
                           close: pd.DataFrame, open_: pd.DataFrame, cfg: dict,
                           model_return: float, *, repetitions: int = REPETITIONS,
                           first_seed: int = FIRST_SEED,
                           eligible_signals: int = ELIGIBLE_SIGNALS,
                           backtester=run_backtest) -> tuple[pd.DataFrame, dict]:
    """Compare fixed-seed random filters with the saved model's validation return."""
    val = opportunities.loc[opportunities.method.eq("ml") & opportunities.split.eq("val")]
    if val.empty or opportunities.split.eq("test").any():
        raise ValueError("Only train/validation opportunities are allowed")
    if val.signal_date.max() > pd.Timestamp(cfg["windows"]["splits"]["val"][1]):
        raise ValueError("Validation signals cross the configured cutoff")
    if repetitions < 1:
        raise ValueError("Need at least one random run")
    rows = []
    for seed in range(first_seed, first_seed + repetitions):
        predictions, threshold = random_scores(val.opp_id, seed, eligible_signals)
        trades, _, score = backtester(
            pairs, close, open_, cfg, predictions=predictions,
            threshold=threshold, cost_mult=cfg["costs"]["stress_multipliers"][0],
            splits=("val",),
        )
        rows.append({"seed": seed, "eligible_signals": eligible_signals,
                     "executed_trades": len(trades),
                     "total_return": float(score["total_return"]),
                     "sharpe": float(score["sharpe"]),
                     "beats_model_return": bool(score["total_return"] > model_return)})
    runs = pd.DataFrame(rows)
    summary = {
        "repetitions": repetitions, "first_seed": first_seed,
        "eligible_signals_per_run": eligible_signals,
        "model_validation_return": model_return,
        "mean_executed_trades": float(runs.executed_trades.mean()),
        "min_executed_trades": int(runs.executed_trades.min()),
        "max_executed_trades": int(runs.executed_trades.max()),
        "mean_return": float(runs.total_return.mean()),
        "mean_sharpe": float(runs.sharpe.mean()),
        "share_beating_model_return": float(runs.beats_model_return.mean()),
    }
    return runs, summary


def main() -> None:
    cfg = load_config()
    output = ROOT / "results" / "phase4"
    validation = json.loads((output / "validation_summary.json").read_text(encoding="utf-8"))
    opportunities = pd.read_parquet(ROOT / "results" / "opportunities.parquet")
    pairs = pd.read_csv(ROOT / "results" / "pairs" / "selected_pairs.csv")
    pairs = pairs.loc[pairs.method.eq("ml")]
    cutoff = cfg["windows"]["splits"]["val"][1]
    runs, summary = compare_random_filters(
        opportunities, pairs, load_close().loc[:cutoff], load_open().loc[:cutoff],
        cfg, float(validation["validation_filtered"]["total_return"]),
    )
    runs.to_csv(output / "random_filter_runs.csv", index=False)
    (output / "random_filter_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
