import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analyst2.random_filter import random_scores


ROOT = Path(__file__).resolve().parents[2]


def test_fixed_seed_scores_select_exactly_requested_signals():
    ids = pd.Series([f"signal-{i}" for i in range(40)])
    first, threshold = random_scores(ids, 123, eligible_signals=7)
    again, repeat_threshold = random_scores(ids, 123, eligible_signals=7)
    pd.testing.assert_frame_equal(first, again)
    assert threshold == repeat_threshold
    assert int(first.prob.ge(threshold).sum()) == 7
    with pytest.raises(ValueError):
        random_scores(pd.Series(["duplicate", "duplicate"]), 123, eligible_signals=1)


def test_saved_random_summary_matches_all_200_runs():
    output = ROOT / "results" / "phase4"
    runs = pd.read_csv(output / "random_filter_runs.csv")
    summary = json.loads((output / "random_filter_summary.json").read_text())
    assert len(runs) == summary["repetitions"] == 200
    assert runs.seed.is_unique
    assert (runs.eligible_signals == summary["eligible_signals_per_run"]).all()
    np.testing.assert_allclose(runs.total_return.mean(), summary["mean_return"])
    np.testing.assert_allclose(runs.sharpe.mean(), summary["mean_sharpe"])
    np.testing.assert_allclose(runs.executed_trades.mean(), summary["mean_executed_trades"])
    np.testing.assert_allclose((runs.total_return > summary["model_validation_return"]).mean(),
                               summary["share_beating_model_return"])
