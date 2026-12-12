# Phase VI spec: Syahid's app pages (the contract)

**Owner:** Syahid (Analyst 1). **Written by:** Lincoln's Claude, 12 Dec 2026, as part of Phase VII.
**Cutoff:** open your pull request by **13 Dec 2026, 2 PM Singapore time**. After that Lincoln may build these
pages himself so the app is ready for the 14 Dec submission.
**Read first:** `START_HERE.md` (rules), `handoff/PHASE_2.md` (how pairs were picked), this file.

The app shell already exists and is live-ready. Your three pages are currently tidy "Coming soon" placeholders.
You replace them. You do **not** touch the shell.

---

## 1. Where the project stands (so your pages tell the right story)

- Phases I to V are merged into `main`. `common/config.yaml` and the model are **FROZEN** (a test fails if they change).
- The final test has been run once (2024 to 4 Dec 2026) and the result is an **honest negative**: no strategy beat
  cash reliably after costs, and the trade filter showed no real skill (ROC-AUC 0.51). Your pages explain **how pairs
  are chosen**; they don't need to sell a profit. Show the method clearly and honestly.

## 2. Deliverables (in priority order)

| # | File | What it is | Must have? |
|---|---|---|---|
| 1 | `analyst1/app_figures.py` | Pure functions that build the data and Plotly figures (no Streamlit inside). Section 4 lists the exact functions. | Yes |
| 2 | `app/pages/3_pair_explorer.py` | Pair explorer page (replace the placeholder) | Yes |
| 3 | `app/pages/1_universe_map.py` | ETF universe map page (replace the placeholder) | Yes |
| 4 | `analyst1/tests/test_app_figures.py` | Tests for deliverable 1 (Section 6) | Yes |
| 5 | `analyst1/make_figures.py` + `docs/figures/phase6_*.png` | 2 to 3 method figures for the slides, rebuilt by `python -m analyst1.make_figures` | Yes |
| 6 | `analyst1/METHODS.md` | One-page plain-English methods note: universe, PCA, OPTICS, the 4-rule screen, the 2 baselines, multiple testing | Yes |
| 7 | `handoff/PHASE_6.md` + entries at the bottom of `docs/DIARY.md` | Hand-off (same headings as `handoff/PHASE_3.md`) and decision-diary entries | Yes |
| 8 | `app/pages/2_heatmap.py` | Correlation heatmap page (replace the placeholder) | Only if time allows |

## 3. How your pages plug into the shell

- The app starts from `streamlit_app.py` (repo root), which runs `app/Home.py`. `Home.py` already lists your three files in the sidebar with their titles
  ("ETF universe map", "Correlation heatmap", "Pair explorer"). **Keep the exact file names.** Do not edit `Home.py` or `streamlit_app.py`.
- A page file is a plain script that Streamlit runs top to bottom. Do **not** call `st.set_page_config` (the shell does).
- Start each page with the shared header, load data through the shared cached loaders, and call your figure functions:

```python
import streamlit as st
from app.lib import data                 # cached loaders (read-only); see app/lib/data.py
from app.lib.ui import page_header       # same title style on every page
from analyst1 import app_figures as fig  # your pure functions

page_header("Pair explorer", "Syahid", "One sentence, in plain English, on what this page shows.")
windows = data.windows()
window_id = st.selectbox("Window", windows.window_id)
...
st.plotly_chart(fig.pair_explorer_figure(series, trades, data.config()), width="stretch")
```

- Loaders you may use from `app/lib/data.py`: `config()`, `close()`, `open_()`, `universe()`, `windows()`,
  `selected_pairs()`, `clusters()`, `cluster_comparison()`, `tests_summary()`, `trades(strategy, split, cost_mult)`.
  `trades()` returns `None` when a run doesn't exist, so handle that.
- Strategy names for `trades()`: `"ml_nofilter"`, `"ml_filtered"`, `"coint"`, `"distance"`. Splits: `"train"`,
  `"val"`, `"test"`. Which saved runs exist: every strategy except `ml_filtered` for train and val (1x, 2x, 4x);
  `ml_filtered` for val (1x only); every strategy for test (1x, 2x, 4x).
- Need a loader that doesn't exist? Write it inside `analyst1/` and cache it with `@st.cache_data` in your page.
  Don't edit `app/lib/`. Tell Lincoln in your hand-off if you think it belongs there.

## 4. Required functions in `analyst1/app_figures.py`

No `import streamlit` in this file, so it can be tested and reused for slide figures. All inputs are DataFrames already
loaded by the page. Return Plotly figures (`plotly.graph_objects.Figure`).

```python
def pca_map_data(close, window, clusters, universe, clusterer="optics") -> pd.DataFrame
    # window = one row of data.windows(). Use ONLY formation-window prices
    # (window.formation_start to window.formation_end). Reuse analyst1.clustering.formation_returns and
    # pca_fingerprints with the saved settings, so the map matches clusters.csv exactly.
    # Columns: ticker, group, cluster_id (-1 = no group), pc1, pc2. One row per ETF that has a full year.

def universe_map_figure(map_df) -> go.Figure
    # Scatter of pc1 vs pc2, one colour per cluster, "no group" (-1) in light grey, hover = ticker + group.

def pair_series(close, pair, window) -> pd.DataFrame
    # pair = one row of data.selected_pairs(). Use the SAVED alpha, beta, spread_mean, spread_std from that row
    # (build a common.spread.SpreadFit and call common.spread.pair_zscore). NEVER refit on trading-window prices.
    # Dates: formation_start to trading_end. Columns: date, price1_norm, price2_norm (each = 100 on the first day),
    # z, phase ("formation" or "trading").

def pair_trades(trades, window_id, etf1, etf2) -> pd.DataFrame
    # The saved trades for this pair and window (may be empty). trades may be None: return an empty frame.

def pair_explorer_figure(series, trades, cfg) -> go.Figure
    # Two stacked panels sharing the date axis:
    #   top: both normalised prices;
    #   bottom: z with horizontal lines at ±entry_z, ±exit_z, ±stop_z read from cfg["signals"]
    #   (never type 2, 0.5 or 3.5), the formation period shaded, and entry/exit markers from trades
    #   (hover: exit_reason, net_pnl).

# Optional (heatmap page):
def correlation_matrix(close, window, clusters, clusterer="optics") -> pd.DataFrame
    # Correlation of formation-window daily returns, rows and columns ordered by cluster_id.
def heatmap_figure(corr) -> go.Figure
```

## 5. What each page should show

**Pair explorer (`3_pair_explorer.py`)** — the most useful page in the demo.
- Pick split (train / validation / test), window, method (default `ml`), and a pair from `selected_pairs()` for that window.
- Show the pair's statistics from the saved row (beta, half-life, cointegration p-value, mean crossings, same group)
  in plain words, for example "half the gap closes in about 7 trading days".
- The two-panel chart from `pair_explorer_figure`.
- A table of the trades on this pair from the saved runs: `ml_nofilter` for that split, plus `ml_filtered` for
  val and test. Columns: entry date, exit date, direction, exit reason, net P&L.
- One caption: "z-scores use the mean and spread fixed from the 12-month formation window; no future prices are used."

**ETF universe map (`1_universe_map.py`).**
- Pick a window (default the first) and a clusterer (OPTICS by default, DBSCAN and k-means to compare).
- The scatter from `universe_map_figure`, plus a small table: cluster id, its ETFs, and how many ML pairs came from it.
- One short paragraph: what PCA and OPTICS do, in plain English, and that grey dots are ETFs that fit no group.

**Correlation heatmap (`2_heatmap.py`, optional).** Pick a window; show `heatmap_figure` with a one-line explanation.

**Method figures (`docs/figures/phase6_*.png`).** 2 to 3 slide-ready PNGs made only from saved files, for example:
PCA variance explained per window; OPTICS vs DBSCAN vs k-means (from `cluster_comparison.csv`); one example pair's
z-score with its trades. Don't redo `docs/figures/multiple_testing.png`; it already exists.

## 6. Rules (non-negotiable)

1. **No downloads.** Never import or call yfinance or any web API. Read only `data/processed/` (through `common.data`
   or `app.lib.data`) and the files under `results/` named above.
2. **Read only, never write** to `data/` or `results/`. The app never trains, refits a model or reruns a backtest.
3. **No config edits.** `common/config.yaml` is frozen; read numbers from it with `data.config()`. Never type a rule
   number (2, 0.5, 3.5, 20) into your code.
4. **Stay in your files:** `analyst1/`, your three `app/pages/` files, `docs/figures/phase6_*.png`,
   `handoff/PHASE_6.md` and new entries at the bottom of `docs/DIARY.md`. Don't edit `app/Home.py`, `app/lib/`,
   `common/`, `analyst2/`, `models/`, `data/`, `requirements.txt` or anyone else's page. Need a new package? Ask Lincoln.
5. **Fast and light.** Each page should load in a few seconds on a small free server. Don't load
   `candidates_all.csv.gz` or `pair_stats_all.parquet` in the app.
6. **Tests must pass.** `python -m pytest` from the repo root, including `app/tests/test_app_smoke.py`, which runs
   every page headlessly and fails if a page raises an error.
7. **Honest labels.** If you show a model probability anywhere, call it "probability the spread converges before stop
   or timeout", never "probability of profit".
8. **Workflow:** work on a new branch `analyst1-app-pages` made from the latest `main`. Commit often. Open a pull
   request into `main` and tell Lincoln. **Don't merge it yourself.**

## 7. Tests to write (`analyst1/tests/test_app_figures.py`)

- `pca_map_data` gives one row per ETF with a full formation year, and its `cluster_id` matches `clusters.csv`
  for that window and clusterer.
- `pair_series` z on a few trading days equals `common.spread.pair_zscore` with the saved fit, and changing a
  trading-window price does not change alpha or beta (no refitting).
- `pair_trades` returns only that pair and window, and an empty frame for `None`.
- Each figure function returns a `go.Figure` with the expected number of traces; the z panel has lines at the
  config's entry, exit and stop levels.

## 8. How to check you're done

```bash
python -m pytest                 # everything passes, including app/tests
streamlit run streamlit_app.py   # click through all pages; no red errors (app/Home.py also works)
python -m analyst1.make_figures  # writes docs/figures/phase6_*.png
```

Then write `handoff/PHASE_6.md` (what was built, results, how to check it, how the next person uses it, choices
made, open questions), add your diary entries, push, open the PR and tell Lincoln. Lincoln's Claude reviews it
against this spec.
