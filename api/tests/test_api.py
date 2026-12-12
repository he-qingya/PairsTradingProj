"""The live engine: health, monitoring, input checks and agreement with the shared code."""
import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_metrics(client):
    h = client.get("/health").json()
    assert h["status"] == "ok" and h["n_etfs"] == 100 and h["last_day"] == "2026-12-04"
    m = client.get("/metrics").json()
    assert "/health" in m["routes"] and m["routes"]["/health"]["requests"] >= 1


def test_universe(client):
    u = client.get("/universe").json()
    assert len(u) == 100 and {"ticker", "group", "first_day"} <= set(u[0])


def test_lab_pair_matches_shared_code(client):
    r = client.post("/lab/pair", json={"etf1": "fxi", "etf2": "EEM", "formation_end": "2021-12-31"})
    assert r.status_code == 200
    d = r.json()
    assert (d["etf1"], d["etf2"]) == ("EEM", "FXI")  # alphabetical, like the project
    assert len(d["screen"]["checks"]) == 4
    assert len(d["series"]["dates"]) == len(d["series"]["z"]) > 300
    assert d["metrics"]["n_trades"] == len(d["trades"])


@pytest.mark.parametrize("body, fragment", [
    ({"etf1": "EEM", "etf2": "EEM", "formation_end": "2021-12-31"}, "two different"),
    ({"etf1": "EEM", "etf2": "NOPE", "formation_end": "2021-12-31"}, "Unknown ETF"),
    ({"etf1": "EEM", "etf2": "FXI", "formation_end": "2026-12-01"}, "4 Nov 2026"),
    ({"etf1": "XLC", "etf2": "XLK", "formation_end": "2018-08-31"}, "days where both"),
])
def test_lab_pair_rejects_bad_input_plainly(client, body, fragment):
    r = client.post("/lab/pair", json=body)
    assert r.status_code == 422 and fragment in r.json()["detail"] and r.json()["request_id"]


def test_what_if_cannot_touch_test_years(client):
    assert client.post("/what-if", json={"split": "test"}).status_code == 422
    assert client.post("/what-if", json={"entry_z": 2, "exit_z": 2.5}).status_code == 422


def test_what_if_frozen_rules_reproduce_saved_baseline(client):
    """With the frozen rules and normal costs, the replay must equal the saved Phase III result."""
    import json
    from common.config import REPO_ROOT
    saved = json.loads((REPO_ROOT / "results/baselines/ml_nofilter_val_1x/metrics.json").read_text())
    d = client.post("/what-if", json={"method": "ml", "split": "val"}).json()
    assert d["metrics"]["n_trades"] == saved["n_trades"]
    assert d["metrics"]["total_return"] == pytest.approx(saved["total_return"], abs=1e-9)


def test_lab_search(client):
    d = client.post("/lab/search", json={"group": "bond", "formation_end": "2019-12-31"}).json()
    assert d["n_tested"] == d["n_etfs"] * (d["n_etfs"] - 1) // 2 and d["n_passed"] <= d["n_tested"]
