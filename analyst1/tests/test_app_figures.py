"""Tests for analyst1/app_figures.py (Phase VI spec, Section 7)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from analyst1 import app_figures as f
from common.config import REPO_ROOT, load_config
from common.data import load_close, load_universe, load_windows
from common.spread import pair_zscore

PAIRS = REPO_ROOT / "results" / "pairs"


@pytest.fixture(scope="module")
def close():
    return load_close()


@pytest.fixture(scope="module")
def windows():
    return load_windows()


@pytest.fixture(scope="module")
def clusters():
    return pd.read_csv(PAIRS / "clusters.csv")


@pytest.fixture(scope="module")
def pairs():
    return pd.read_csv(PAIRS / "selected_pairs.csv")


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def _window(windows, wid):
    return windows[windows.window_id == wid].iloc[0]


def _ml_pair(pairs, wid):
    return pairs[(pairs.window_id == wid) & (pairs.method == "ml")].iloc[0]


# ---------------------------------------------------------------- pca_map_data

@pytest.mark.parametrize("wid,clusterer", [("W01", "optics"), ("W01", "kmeans"), ("W15", "dbscan")])
def test_pca_map_one_row_per_full_history_etf_and_matches_saved_clusters(close, windows, clusters, wid, clusterer):
    w = _window(windows, wid)
    m = f.pca_map_data(close, w, clusters, load_universe(), clusterer)
    full = close.loc[w.formation_start:w.formation_end]
    full_tickers = sorted(full.columns[full.notna().all()])
    assert sorted(m.ticker) == full_tickers
    assert m.ticker.is_unique
    assert list(m.columns) == ["ticker", "group", "cluster_id", "pc1", "pc2"]
    saved = clusters[(clusters.window_id == wid) & (clusters.clusterer == clusterer)].set_index("ticker").cluster_id
    assert (m.set_index("ticker").cluster_id == saved.reindex(m.ticker)).all()


def test_pca_map_uses_formation_prices_only(close, windows, clusters):
    w = _window(windows, "W01")
    before = f.pca_map_data(close, w, clusters, load_universe())
    shocked = close.copy()
    after_formation = shocked.index > w.formation_end
    shocked.loc[after_formation] = shocked.loc[after_formation] * 3.0
    after = f.pca_map_data(shocked, w, clusters, load_universe())
    np.testing.assert_allclose(before.pc1, after.pc1)
    np.testing.assert_allclose(before.pc2, after.pc2)


# ---------------------------------------------------------------- pair_series

def test_pair_series_z_equals_saved_fit_zscore(close, windows, pairs):
    p = _ml_pair(pairs, "W19")
    w = _window(windows, "W19")
    s = f.pair_series(close, p, w)
    expected = pair_zscore(close[p.etf1], close[p.etf2], f.saved_fit(p))
    trading = s[s.phase == "trading"].iloc[[0, 10, 50, -1]]
    np.testing.assert_allclose(trading.z.to_numpy(), expected.reindex(trading.date).to_numpy())
    assert s.date.iloc[0] >= w.formation_start and s.date.iloc[-1] <= w.trading_end
    assert set(s.phase) == {"formation", "trading"}
    assert s.price1_norm.iloc[0] == pytest.approx(100) and s.price2_norm.iloc[0] == pytest.approx(100)


def test_pair_series_never_refits_on_trading_prices(close, windows, pairs):
    p = _ml_pair(pairs, "W19")
    w = _window(windows, "W19")
    base = f.pair_series(close, p, w)
    shocked = close.copy()
    day = base[base.phase == "trading"].date.iloc[20]
    shocked.loc[day, p.etf1] *= 1.10
    after = f.pair_series(shocked, p, w)
    # Formation z (which depends only on alpha, beta, mean, std) is unchanged, so nothing was refitted...
    form = base.phase == "formation"
    np.testing.assert_allclose(base.z[form], after.z[form])
    # ...and the shocked day's z moves by exactly ln(1.10) / spread_std, the saved fit applied to the new price.
    i = base.index[base.date == day][0]
    assert after.z[i] - base.z[i] == pytest.approx(np.log(1.10) / p.spread_std)
    assert f.saved_fit(p).beta == p.beta and f.saved_fit(p).alpha == p.alpha


# ---------------------------------------------------------------- pair_trades

def test_pair_trades_filters_to_one_pair_and_window():
    trades = pd.read_parquet(REPO_ROOT / "results" / "baselines" / "ml_nofilter_val_1x" / "trades.parquet")
    row = trades.iloc[0]
    sel = f.pair_trades(trades, row.window_id, row.etf1, row.etf2)
    assert len(sel) >= 1
    assert (sel.window_id == row.window_id).all()
    assert (sel.etf1 == row.etf1).all() and (sel.etf2 == row.etf2).all()
    assert sel.entry_date.is_monotonic_increasing


def test_pair_trades_none_gives_empty_frame():
    out = f.pair_trades(None, "W01", "AGG", "BND")
    assert isinstance(out, pd.DataFrame) and out.empty
    assert f.trade_table(out, "AGG", "BND").empty


# ---------------------------------------------------------------- figures

def test_universe_map_figure_one_trace_per_cluster(close, windows, clusters):
    m = f.pca_map_data(close, _window(windows, "W01"), clusters, load_universe())
    fig = f.universe_map_figure(m)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == m.cluster_id.nunique()
    noise = [t for t in fig.data if t.name == "No group"]
    assert noise and noise[0].marker.color == f.NOISE_COLOUR


@pytest.mark.parametrize("with_trades", [True, False])
def test_pair_explorer_figure_traces_and_config_lines(close, windows, pairs, cfg, with_trades):
    trades = pd.read_parquet(REPO_ROOT / "results" / "baselines" / "ml_nofilter_val_1x" / "trades.parquet")
    row = trades.iloc[0]
    p = pairs[(pairs.window_id == row.window_id) & (pairs.method == "ml")
              & (pairs.etf1 == row.etf1) & (pairs.etf2 == row.etf2)].iloc[0]
    s = f.pair_series(close, p, _window(windows, row.window_id))
    t = f.pair_trades(trades if with_trades else None, row.window_id, row.etf1, row.etf2)
    fig = f.pair_explorer_figure(s, t, cfg)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 5
    assert len(fig.data[3].x) == len(t) and len(fig.data[4].x) == len(t)
    sig = cfg["signals"]
    hlines = {round(sh.y0, 6) for sh in fig.layout.shapes if sh.y0 == sh.y1 and sh.type == "line"}
    for level in (sig["entry_z"], sig["exit_z"], sig["stop_z"]):
        assert round(level, 6) in hlines and round(-level, 6) in hlines


def test_describe_pair_is_plain_english(pairs):
    lines = f.describe_pair(_ml_pair(pairs, "W01"))
    assert len(lines) == 5 and any("half" in s.lower() for s in lines)
    assert not any("profit" in s.lower() for s in lines)


def test_correlation_matrix_and_heatmap(close, windows, clusters):
    w = _window(windows, "W01")
    corr = f.correlation_matrix(close, w, clusters)
    assert corr.shape[0] == corr.shape[1]
    np.testing.assert_allclose(np.diag(corr), 1.0)
    ids = corr.attrs["cluster_id"]
    real = [c for c in ids if c >= 0]
    assert real == sorted(real) and ids[len(real):] == [-1] * (len(ids) - len(real))
    assert len(f.heatmap_figure(corr).data) == 1


# ---------------------------------------------------------------- my pages actually render
# Streamlit's AppTest reports nothing when a page fails to compile (a syntax error leaves
# at.exception empty), so app/tests/test_app_smoke.py can pass on a broken page. These checks close
# that gap for Syahid's pages: each file must compile, and running it must draw its title.

MY_PAGES = {"1_universe_map.py": "ETF universe map", "2_heatmap.py": "Correlation heatmap",
            "3_pair_explorer.py": "Pair explorer"}


@pytest.mark.parametrize("name,title", MY_PAGES.items())
def test_my_page_compiles_and_draws_its_title(name, title):
    from streamlit.testing.v1 import AppTest

    path = REPO_ROOT / "app" / "pages" / name
    compile(path.read_text(encoding="utf-8"), str(path), "exec")  # raises SyntaxError if broken
    at = AppTest.from_file(str(path), default_timeout=120)
    at.run()
    assert not at.exception
    assert [t.value for t in at.title] == [title]
