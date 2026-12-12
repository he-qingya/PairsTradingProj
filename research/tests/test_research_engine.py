"""The research engine must reproduce the official backtester exactly, and must refuse the test years."""
import json
from pathlib import Path

import pandas as pd
import pytest

from common.config import load_config
from common.data import load_close, load_open
from research.engine import run_variant

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def data():
    return load_config(), load_close(), load_open(), pd.read_csv(ROOT / "results/pairs/selected_pairs.csv")


@pytest.mark.parametrize("method,name", [("ml", "ml_nofilter"), ("distance", "distance")])
@pytest.mark.parametrize("split", ["train", "val"])
def test_matches_official_baselines(data, method, name, split):
    cfg, close, open_, pairs = data
    trades, _, m = run_variant(pairs[pairs.method == method], close, open_, cfg, splits=(split,))
    ref = json.loads((ROOT / f"results/baselines/{name}_{split}_1x/metrics.json").read_text())
    official = pd.read_parquet(ROOT / f"results/baselines/{name}_{split}_1x/trades.parquet")
    assert m["n_trades"] == ref["n_trades"]
    assert m["total_return"] == pytest.approx(ref["total_return"], abs=1e-12)
    assert trades.net_pnl.to_numpy() == pytest.approx(official.net_pnl.to_numpy(), abs=1e-9)


def test_refuses_test_windows(data):
    cfg, close, open_, pairs = data
    with pytest.raises(ValueError):
        run_variant(pairs[pairs.method == "ml"], close, open_, cfg, splits=("test",))
