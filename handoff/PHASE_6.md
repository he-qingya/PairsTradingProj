# Phase VI hand-off: App pages (Analyst 1 brief, B2 Step 7)

**Status:** built and tested on branch `analyst1-app-pages`, waiting for Lincoln's review and merge (checkpoint CP6).
**Built by:** Syahid, with Claude, 12 Dec 2026, to the contract in `handoff/PHASE_6_SPEC.md`.
**Next phase:** Phase VII (Lincoln) integrates these pages into the deployed app.

## What was built, in plain English

1. **`analyst1/app_figures.py`**: pure functions (no Streamlit inside) that build each page's data and Plotly
   charts. They're written once and used by the pages, the tests and the slide figures. All the spec functions are
   there, plus a few small helpers (`cluster_table`, `describe_pair`, `trade_table`, `marker_points`, `saved_fit`).
2. **Pair explorer** (`app/pages/3_pair_explorer.py`). Pick a period, window, method (default ML) and pair.
   The page shows the pair's saved statistics, each explained in a plain sentence ("half the gap closes in about
   2 trading days"). Below that is the two-panel chart (both prices rescaled to 100, then the z-score with the entry,
   exit and stop lines from the config, the formation window shaded, and the trade markers), plus the trade table
   from the saved runs: `ml_nofilter` for every period, and `ml_filtered` too for validation and test. The pair
   list puts the pairs that actually traded first, so the default pick always has something to show. The
   coint and distance methods show their own saved trades.
3. **ETF universe map** (`app/pages/1_universe_map.py`). Every ETF is a dot placed by its first two PCA themes
   and coloured by cluster, with "no group" in grey. You can switch between OPTICS, DBSCAN and k-means. Headline
   numbers, a plain-English paragraph on PCA and OPTICS, that window's actual multiple-testing numbers (from
   `tests_summary.csv`) and a table of each group, its ETFs and its ML pairs.
4. **Correlation heatmap** (`app/pages/2_heatmap.py`, the optional page). Formation-window return correlations,
   sorted by group so the groups show as red blocks along the diagonal.
5. **Slide figures** (`python -m analyst1.make_figures`): `docs/figures/phase6_pca_variance.png`,
   `phase6_clusterer_comparison.png`, `phase6_example_pair.png`.
6. **`analyst1/METHODS.md`**: a one-page methods note covering the universe, PCA, OPTICS, the 4-rule screen, the
   two baselines, multiple testing, and what the method does and doesn't show.

## Results

These pages explain the method. They don't produce new results. A few things they make easy to show:

- **5 PCA themes explain 68% to 85% of daily movement** in every window (77% on average).
- **OPTICS vs DBSCAN vs k-means:** 158 vs 542 vs 641 pairs tested a window, silhouette 0.58 vs 0.56 vs 0.45, and
  similar pass rates (9.2%, 9.8%, 9.0%).
- **Multiple testing, per window:** for example in W01, testing every pair would mean 4,371 tests and about 219 lucky
  passes. Testing inside OPTICS groups means 232 tests (about 12 lucky passes), and 34 pairs were kept.
- **A good demo pair:** EEM/IEMG in W19 (validation). It passes every test (beta 0.97, half-life 2 days), then
  breaks apart in spring 2021: the z-score runs to about −6 and the stop-loss fires. It's an honest picture of why a
  "perfect" pair can still lose.
- **Slide example:** EWH/MCHI in W14 (training years). Five bets: three converge, one timeout, and one stop-loss that
  wipes out all the gains (net −$62).

## How to check it worked

```bash
python -m pytest                 # 120 passed after merging main (16 new in analyst1/tests/test_app_figures.py)
streamlit run streamlit_app.py   # open the three "How we pick pairs" pages (app/Home.py also works)
python -m analyst1.make_figures  # rewrites docs/figures/phase6_*.png
```

The new tests check that:

- the map has one row per ETF with a full formation year, its clusters match `clusters.csv` (three window and
  clusterer combinations), and it doesn't change when later prices change;
- the pair z equals `pair_zscore` with the saved fit;
- shocking a trading-window price leaves the formation z untouched and moves that day's z by exactly
  ln(1.10) / spread_std, so nothing is refitted;
- `pair_trades` filters correctly and handles `None`;
- each figure has the expected traces, and the z panel has lines at the config's ±entry, ±exit and ±stop;
- each of the three pages compiles and draws its title.

On top of the test suite, a headless click-through tried every period × method × first/middle/last window, the
last pair and every trade-marker option on the explorer, and all three clusterers on the map: 96 page states and
no errors. I also checked each page by eye in a browser.

## How to use it (Phase VII)

- The pages only read files through `app/lib/data.py` (`config, close, universe, windows, selected_pairs, clusters,
  tests_summary, trades`). They write nothing, never call yfinance, and never refit or rerun anything.
- Each page caches its slow step (`@st.cache_data` on PCA, the pair series and the correlations), keyed by window
  and pair. A cold run takes about 2 s for the map (the first page also loads the prices) and
  under 0.5 s for the others, on this 2-core machine.
- The slide figures need only `python -m analyst1.make_figures`. To change the example pair, edit `EXAMPLE` at the top
  of `analyst1/make_figures.py` (keep it to a training window).

## Choices made (please confirm or change)

1. **Trade markers sit on the signal day, not the fill day.** A triangle is drawn where z crossed ±entry
   (`signal_date`, `signal_z`), and a cross where the exit rule fired (`exit_signal_date`, `exit_z`). The hover text
   gives the fill date ("filled at the next open"). Drawing on the fill day put some triangles at z ≈ 1.4, which looked
   like a rule break when it was just the overnight move.
2. **Slide figures use matplotlib**, because saving Plotly charts as PNG needs `kaleido`, which isn't in
   `requirements.txt`. I didn't add a package.
3. **The explorer also shows coint and distance pairs**, with their own saved trades. The spec asked for ML by
   default, which it is.
4. **The universe map's group table counts ML pairs inside each group for every clusterer.** ML pairs come from
   OPTICS, so for DBSCAN and k-means the column says "ML pairs (from OPTICS) inside this group".
5. **`width="stretch"`** instead of `use_container_width=True`, which Streamlit 1.68 warns is being removed.
6. The z-panel label "formation window: alpha, beta, mean and std fitted here" and the caption required by the spec
   both make the no-look-ahead point visible on the chart itself.

## Known issues and open questions

- **The page smoke test can pass on a broken page (please look, Lincoln).** Streamlit's `AppTest` reports nothing
  when a page fails to compile: a syntax error leaves `at.exception` empty, so `app/tests/test_app_smoke.py` passes.
  I hit this with a typo in my own page and only caught it in the browser. My test now compiles my three pages and
  checks that each draws its title. You might add the same `compile(...)` check (or an `at.title` check) to the smoke
  test so it covers every page. I didn't touch `app/tests/`.
- On a cold server start, opening a page URL directly can show a `ModuleNotFoundError` for a moment before
  `Home.py` has run and set the import path. A reload fixes it, and loading from the home page never shows it. Worth
  checking once on the deployed app.
- In the universe map, most stock funds crowd into one corner, because theme 1 (the whole market) moves them all
  alike. A caption tells viewers to drag a box to zoom in.
- Not touched: `app/Home.py`, `app/lib/`, `app/tests/`, `common/`, `analyst2/`, `models/`, `data/`, `results/`,
  `requirements.txt`.
