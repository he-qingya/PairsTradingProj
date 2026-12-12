"""Hand-checked trades for the backtester (B1 Step 3: "check 3 trades by hand").

A tiny made-up market: ETF B always costs $100, so with alpha 0, beta 1, mean 0 and std 0.01
the z-score is simply  z = ln(A / 100) / 0.01. We choose z each day, build A's close from it,
and pick the opens by hand. Each test then works the profit out on paper and checks the engine.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from common.backtester import first_exit, make_opp_id, run_backtest, signal_days
from common.config import load_config

STD = 0.01
FORM_DAYS = 40


def _market(z_paths: dict[str, list[float]], opens: dict[str, dict[int, float]] | None = None):
    """Closes and opens for ETFs whose z against B (always $100) follows z_paths in trading."""
    n_trade = len(next(iter(z_paths.values())))
    dates = pd.bdate_range("2020-01-01", periods=FORM_DAYS + n_trade)
    close = pd.DataFrame(index=dates)
    close["B"] = 100.0
    rng = np.random.default_rng(0)
    for name, zs in z_paths.items():
        form = rng.normal(0, 0.5, FORM_DAYS)
        form[-1] = 0.0  # formation ends at z = 0, so day 0 can cross
        close[name] = 100.0 * np.exp(np.concatenate([form, zs]) * STD)
    open_ = close.shift(1).bfill()  # default: open = yesterday's close
    for name, fixed in (opens or {}).items():
        for day, px in fixed.items():
            open_.iloc[FORM_DAYS + day, open_.columns.get_loc(name)] = px
    windows = pd.DataFrame([{
        "window_id": "W01", "formation_start": dates[0], "formation_end": dates[FORM_DAYS - 1],
        "trading_start": dates[FORM_DAYS], "trading_end": dates[-1], "split": "train"}])
    return close, open_, windows, dates[FORM_DAYS:]


def _pairs(*etfs, method="distance"):
    return pd.DataFrame([{"window_id": "W01", "method": method, "etf1": e, "etf2": "B",
                          "alpha": 0.0, "beta": 1.0, "spread_mean": 0.0, "spread_std": STD}
                         for e in etfs])


def _cfg(**sizing):
    cfg = load_config()
    cfg["sizing"].update(sizing)
    return cfg


def _a_close(z):
    return 100.0 * math.exp(z * STD)


TC, BORROW = 0.0005, 0.01 / 252


def test_trade_1_converge_and_trade_2_stop_then_blocked():
    # day:      0    1    2    3    4    5     6     7    8    9     10   11
    z_a = [0.0, 2.5, 1.5, 0.4, 0.3, -2.2, -3.6, -3.0, 0.0, -2.5, -2.6, 0.0]
    close, open_, windows, days = _market({"A": z_a}, opens={"A": {2: 102.0, 4: 100.5, 6: 97.0, 8: 96.0}})
    trades, equity, metrics = run_backtest(_pairs("A"), close, open_, _cfg(), windows=windows, spy=close["B"])

    assert len(trades) == 2, "the day-9 signal must be ignored: the pair is blocked after its stop"

    # Trade 1: signal day 1 (z +2.5 > 2, A is rich): short A, buy B at day 2's open.
    t1 = trades.iloc[0]
    assert t1.direction == -1 and t1.signal_date == days[1] and t1.entry_date == days[2]
    sh_a = 1000 / 102.0                      # 9.8039 shares of A shorted
    assert t1.shares1 == pytest.approx(-sh_a) and t1.shares2 == pytest.approx(10.0)
    # z = 0.4 at day 3's close (<= 0.5): converge, exit at day 4's open (A = 100.5, B = 100)
    assert t1.exit_reason == "converge" and t1.exit_date == days[4]
    gross = sh_a * (102.0 - 100.5)           # short A made $1.50 a share; B did not move
    costs = TC * 2000 + TC * (sh_a * 100.5 + 1000)
    borrow = BORROW * sh_a * (_a_close(1.5) + _a_close(0.4))   # short held over 2 closes
    assert t1.gross_pnl == pytest.approx(gross)               # +14.71
    assert t1.transaction_costs == pytest.approx(costs)       # 1.00 + 0.99
    assert t1.borrow_costs == pytest.approx(borrow)           # about 0.08
    assert t1.net_pnl == pytest.approx(gross - costs - borrow)
    assert t1.holding_days == 2

    # Trade 2: z crosses -2 on day 5 (A cheap): buy A, short B at day 6's open (A = 97).
    # z = -3.6 at day 6's close (>= 3.5): stop, exit at day 7's open (A = day 6 close).
    t2 = trades.iloc[1]
    assert t2.direction == 1 and t2.entry_date == days[6] and t2.exit_reason == "stop"
    exit_a = _a_close(-3.6)
    gross2 = 1000 / 97.0 * (exit_a - 97.0)
    costs2 = TC * 2000 + TC * (1000 / 97.0 * exit_a + 1000)
    borrow2 = BORROW * 10.0 * 100.0          # short B held over 1 close
    assert t2.net_pnl == pytest.approx(gross2 - costs2 - borrow2)

    # The account ends at 10,000 + both net results, and nothing is left open.
    assert equity["equity"].iloc[-1] == pytest.approx(10_000 + t1.net_pnl + t2.net_pnl)
    assert metrics["n_trades"] == 2


def test_trade_3_window_end_closes_at_the_last_close():
    z_c = [0.0, 0.5, 1.0, -2.4, -1.8, -1.5]
    close, open_, windows, days = _market({"C": z_c}, opens={"C": {4: 98.0}})
    trades, equity, _ = run_backtest(_pairs("C"), close, open_, _cfg(), windows=windows, spy=close["B"])
    assert len(trades) == 1
    t = trades.iloc[0]
    # Signal day 3, buy C / short B at day 4's open, still open on the last day (5): close at day 5's close.
    assert t.entry_date == days[4] and t.exit_date == days[5] and t.exit_reason == "window_end"
    last_c = _a_close(-1.5)
    gross = 1000 / 98.0 * (last_c - 98.0)
    costs = TC * 2000 + TC * (1000 / 98.0 * last_c + 1000)
    borrow = BORROW * 1000 * 2               # short B ($1,000) over the closes of days 4 and 5
    assert t.net_pnl == pytest.approx(gross - costs - borrow)
    assert t.holding_days == 2


def test_timeout_after_20_trading_days():
    z = [0.0, 2.2] + [1.5] * 25
    close, open_, windows, days = _market({"A": z})
    trades, _, _ = run_backtest(_pairs("A"), close, open_, _cfg(), windows=windows, spy=close["B"])
    t = trades.iloc[0]
    assert t.exit_reason == "timeout"
    assert t.exit_signal_date == days[1 + 20] and t.exit_date == days[22]
    # the shared helper gives the same answer (and Rule 5's label would be 0)
    zs = pd.Series(z)
    assert first_exit(zs, 1, load_config()) == (21, "timeout")


def test_reentry_needs_a_fresh_crossing():
    # converges on day 3, but z is still beyond 2 on days 4-5 only after going back inside 2
    z = [0.0, 2.5, 1.0, 0.2, 2.6, 2.7, 0.1, 0.0]
    close, open_, windows, _ = _market({"A": z})
    trades, _, _ = run_backtest(_pairs("A"), close, open_, _cfg(), windows=windows, spy=close["B"])
    assert len(trades) == 2  # day 1 and day 4 crossings; day 5 is the same stretch, not a new signal


def test_slots_rank_by_abs_z_and_etf_cap():
    z = {"A": [0.0, 2.1, 0.0, 0.0], "C": [0.0, 2.9, 0.0, 0.0], "D": [0.0, 2.5, 0.0, 0.0]}
    close, open_, windows, _ = _market(z)
    # one slot: only the biggest stretch (C, |z| 2.9) is taken
    trades, _, _ = run_backtest(_pairs("A", "C", "D"), close, open_, _cfg(n_slots=1),
                                windows=windows, spy=close["B"])
    assert trades["etf1"].tolist() == ["C"]
    # ten slots, but every pair uses B and at most 2 open trades may share an ETF
    trades, _, _ = run_backtest(_pairs("A", "C", "D"), close, open_, _cfg(), windows=windows, spy=close["B"])
    assert sorted(trades["etf1"]) == ["C", "D"]


def test_ml_uses_predictions_and_threshold():
    z = {"A": [0.0, 2.1, 0.0, 0.0], "C": [0.0, 2.9, 0.0, 0.0]}
    close, open_, windows, days = _market(z)
    preds = pd.DataFrame({"opp_id": [make_opp_id("W01", "ml", "A", "B", days[1]),
                                     make_opp_id("W01", "ml", "C", "B", days[1])],
                          "prob": [0.8, 0.4]})
    trades, _, _ = run_backtest(_pairs("A", "C", method="ml"), close, open_, _cfg(), windows=windows,
                                predictions=preds, threshold=0.6, spy=close["B"])
    assert trades["etf1"].tolist() == ["A"] and trades["prob"].iloc[0] == pytest.approx(0.8)


def test_cost_mult_scales_costs():
    z = [0.0, 2.5, 1.5, 0.4, 0.3, 0.0]
    close, open_, windows, _ = _market({"A": z})
    t1, _, _ = run_backtest(_pairs("A"), close, open_, _cfg(), windows=windows, spy=close["B"])
    t2, _, _ = run_backtest(_pairs("A"), close, open_, _cfg(), windows=windows, spy=close["B"], cost_mult=2.0)
    assert t2.transaction_costs.iloc[0] == pytest.approx(2 * t1.transaction_costs.iloc[0])
    assert t2.borrow_costs.iloc[0] == pytest.approx(2 * t1.borrow_costs.iloc[0])
    assert t2.gross_pnl.iloc[0] == pytest.approx(t1.gross_pnl.iloc[0])


def test_cash_baseline_and_test_guard():
    close, open_, windows, _ = _market({"A": [0.0] * 5})
    empty = _pairs("A").iloc[0:0]
    trades, equity, m = run_backtest(empty, close, open_, _cfg(), windows=windows, spy=close["B"])
    assert len(trades) == 0 and (equity["equity"] == 10_000).all() and m["sharpe"] == 0.0
    with pytest.raises(ValueError, match="Rule 7"):
        run_backtest(empty, close, open_, _cfg(), windows=windows, splits=("test",))


def test_signal_days_counts_only_crossings():
    z = pd.Series([0.0, 2.1, 2.5, 1.9, 2.2, -2.3])
    # day 5 flips from +2.2 to -2.3 without a close inside 2, so it is the same stretch (no new signal)
    assert signal_days(z, 2.0).tolist() == [False, True, False, False, True, False]
