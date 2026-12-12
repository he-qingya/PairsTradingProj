"""The website's static data must match the saved results it was exported from.

If a saved result changes, rerun `python -m scripts.export_web_data` and commit web/public/data.
"""
import json

import pytest

from common.config import REPO_ROOT
from scripts import export_web_data as ex

WEB = REPO_ROOT / "web" / "public" / "data"


def test_scoreboard_matches_saved_results():
    shipped = json.loads((WEB / "scoreboard.json").read_text())
    fresh = ex.records(ex.scoreboard())
    assert len(shipped) == len(fresh)
    for a, b in zip(shipped, fresh):
        assert (a["strategy"], a["split"], a["cost_mult"]) == (b["strategy"], b["split"], b["cost_mult"])
        for k in ("total_return", "sharpe", "max_drawdown", "n_trades"):
            assert a[k] == pytest.approx(b[k], abs=1e-6), (a["strategy"], a["split"], k)


def test_headline_final_test_numbers():
    rows = {(r["strategy"], r["split"], r["cost_mult"]): r for r in json.loads((WEB / "scoreboard.json").read_text())}
    ours = rows[("ml_filtered", "test", 1.0)]
    assert round(ours["total_return"] * 100, 2) == -1.68 and ours["n_trades"] == 31


def test_every_window_has_universe_and_pairs_files():
    windows = json.loads((WEB / "meta.json").read_text())["windows"]
    assert len(windows) == 30
    for w in windows:
        assert (WEB / "universe" / f"{w['window_id']}.json").exists()
        assert (WEB / "corr" / f"{w['window_id']}.json").exists()
        assert (WEB / "pairs" / f"{w['window_id']}.json").exists()
