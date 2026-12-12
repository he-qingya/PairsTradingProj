"""Metrics checked against numbers worked out by hand."""
import numpy as np
import pandas as pd
import pytest

from common.config import load_config
from common.metrics import compute_metrics, max_drawdown


def _equity(values):
    idx = pd.bdate_range("2021-01-04", periods=len(values))
    return pd.DataFrame({"equity": values, "window_id": "W01", "split": "train"}, index=idx)


def _trades(pnls, holds):
    return pd.DataFrame({"net_pnl": pnls, "holding_days": holds, "transaction_costs": 2.0,
                         "borrow_costs": 0.1, "exit_reason": "converge", "split": "train"})


def test_drawdown_return_win_rate():
    eq = _equity([10_500.0, 11_000.0, 9_900.0, 10_200.0])
    m = compute_metrics(_trades([500.0, -1100.0, 300.0], [3, 5, 4]), eq, load_config())
    assert m["total_return"] == pytest.approx(0.02)
    assert m["max_drawdown"] == pytest.approx(9_900 / 11_000 - 1)  # the plan's -10% example
    assert m["win_rate"] == pytest.approx(2 / 3)
    assert m["avg_holding_days"] == pytest.approx(4.0)
    assert max_drawdown(eq["equity"], 10_000) == pytest.approx(-0.1)


def test_sharpe_by_hand():
    r = np.array([0.01, -0.005, 0.002, 0.004])
    eq = _equity(10_000 * np.cumprod(1 + r))
    m = compute_metrics(_trades([1.0], [1]), eq, load_config())
    assert m["sharpe"] == pytest.approx(r.mean() / r.std(ddof=1) * np.sqrt(252))


def test_bust_is_flagged():
    eq = _equity([5_000.0, -100.0, -500.0])
    m = compute_metrics(_trades([-10_500.0], [2]), eq, load_config())
    assert m["went_bust"] and m["first_bust_date"] == "2021-01-05"
