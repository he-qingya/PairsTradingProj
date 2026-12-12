"""Phase V preflight checks; these tests do not evaluate any test window."""
from pathlib import Path

import pandas as pd
import pytest

from analyst2 import phase5
from common.config import load_config


def test_frozen_model_and_feature_order_are_intact():
    model, threshold, features = phase5.verify_frozen_inputs(load_config())
    assert hasattr(model, "predict_proba")
    assert threshold["threshold"] == 0.3
    assert features == list(phase5.FEATURES)


def test_calendar_year_returns_use_prior_year_end_value():
    equity = pd.DataFrame(
        {"equity": [11000.0, 12100.0]},
        index=pd.to_datetime(["2022-12-30", "2023-01-03"]),
    )
    trades = pd.DataFrame(columns=["signal_date"])
    result = phase5.yearly_breakdown(equity, trades, load_config())
    assert result.year.tolist() == [2022, 2023]
    assert result.total_return.tolist() == pytest.approx([0.1, 0.1])


def test_group_breakdown_reports_trade_pnl_not_portfolio_return():
    trades = pd.DataFrame({"etf1": ["AAA", "AAA"], "etf2": ["BBB", "CCC"],
                           "net_pnl": [5.0, -2.0]})
    universe = pd.DataFrame({"ticker": ["AAA", "BBB", "CCC"],
                             "group": ["sector", "sector", "bond"]})
    result = phase5.group_breakdown(trades, universe)
    assert result.executed_trades.sum() == 2
    assert result.net_pnl_usd.sum() == pytest.approx(3.0)
    assert "total_return" not in result.columns


def test_final_command_refuses_an_existing_output_directory(monkeypatch, tmp_path: Path):
    existing = tmp_path / "phase5"
    existing.mkdir()
    monkeypatch.setattr(phase5, "OUTPUT", existing)
    with pytest.raises(FileExistsError, match="cannot be rerun"):
        phase5.run()
