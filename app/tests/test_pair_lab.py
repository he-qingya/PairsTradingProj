"""The Pair lab must treat a pair exactly as the project's own pipeline did."""
import pandas as pd
import pytest

from app.lib import pair_lab as lab
from common.config import REPO_ROOT, load_config
from common.data import load_close, load_open, load_windows

CFG = load_config()


@pytest.fixture(scope="module")
def close():
    return load_close()


def test_screen_matches_saved_phase2_pair(close):
    saved = pd.read_csv(REPO_ROOT / "results" / "pairs" / "selected_pairs.csv")
    row = saved[(saved.window_id == "W21") & (saved.method == "ml")].iloc[0]
    w = load_windows().set_index("window_id").loc["W21"]
    r = lab.screen_pair(close, row.etf1, row.etf2, w.formation_start, w.formation_end, CFG)
    for k in ("alpha", "beta", "spread_std", "coint_pvalue", "half_life"):
        assert r[k] == pytest.approx(row[k], abs=1e-8), k
    assert r["n_crossings"] == row.n_crossings and r["passes"]


def test_backtest_matches_saved_trades_for_that_pair(close):
    """A lab run on one saved pair gives the same trades as the saved validation run, when that pair
    traded alone (no slot or ETF-cap competition), which we check on its first trade."""
    w = load_windows().set_index("window_id").loc["W21"]
    saved = pd.read_parquet(REPO_ROOT / "results" / "baselines" / "ml_nofilter_val_1x" / "trades.parquet")
    first = saved[saved.window_id == "W21"].sort_values("entry_date").iloc[0]
    r = lab.screen_pair(close, first.etf1, first.etf2, w.formation_start, w.formation_end, CFG)
    trades, _, _ = lab.lab_backtest(close, load_open(), r, (w.formation_start, w.formation_end),
                                    (w.trading_start, w.trading_end), CFG)
    t0 = trades.sort_values("entry_date").iloc[0]
    assert t0.entry_date == first.entry_date and t0.exit_date == first.exit_date
    assert t0.net_pnl == pytest.approx(first.net_pnl, abs=1e-6)


def test_lab_never_writes_results(close, tmp_path):
    before = sorted(p.stat().st_mtime for p in (REPO_ROOT / "results").rglob("*") if p.is_file())
    r = lab.screen_pair(close, "XLE", "XOP", "2021-01-01", "2021-12-31", CFG)
    lab.lab_backtest(close, load_open(), r, ("2021-01-01", "2021-12-31"), ("2022-01-01", "2022-06-30"), CFG)
    after = sorted(p.stat().st_mtime for p in (REPO_ROOT / "results").rglob("*") if p.is_file())
    assert before == after


def test_too_little_history_is_a_clear_error(close):
    with pytest.raises(ValueError):
        lab.screen_pair(close, "XLC", "XLK", "2011-01-01", "2011-12-31", CFG)  # XLC started in 2018
