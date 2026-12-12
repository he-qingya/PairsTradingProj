# Post-hoc research: why the strategy loses, and what would improve it

**Status: research only, added 12 Dec 2026, after the official final test (Phase V).** Nothing in this
folder changes `common/config.yaml`, the frozen model in `models/`, or any official result in `results/`.
The official numbers are still the Phase V ones in `results/phase5/FINAL_TEST_REPORT.md`.

The plain-English findings are in **[`REPORT.md`](REPORT.md)**. This file explains how the research was done
and how anyone can rerun and check it.

## The rules we followed (so the research can't fool us)

1. **Pick on train, check on validation.** Every idea was backtested on train (2012 to 2020) and validation
   (2021 to 2023) separately. The one "winner" was chosen by a rule that only looks at train
   (`05_select.py`). Validation was only used to check it.
2. **Every try is logged.** Every backtest any script runs is appended to `out/variant_log.csv`
   (627 rows, 87 distinct strategy configurations, plus random-filter controls). Two early Kalman attempts
   that were not logged are added to the count by hand (`UNLOGGED_TRIES` in `05_select.py`).
3. **Correct for trying many things.** The winner's Sharpe is judged with the *deflated Sharpe ratio*
   (Bailey and Lopez de Prado, 2014), which asks how good the best of 87 tries would look by luck alone.
4. **Check against a second pair set and higher costs.** Each idea also runs on the cointegration-only pairs
   (about 20 times more trades) and at 2x costs. A real improvement should not collapse there.
5. **The test years are spent.** The research engine refuses 2024+ windows. The only exception is
   `06_second_look.py`, which runs **once**, for the one variant picked on train, after that pick was committed
   to git. Its result is labelled a **second look**, not a clean test, because we had already seen the
   Phase V test results.

## How to rerun everything

From the repo root, after `python -m pip install -r requirements.txt` (no new packages are needed):

```bash
python -m pytest research/tests -q     # 5 checks (also part of the normal `python -m pytest` run): the research engine matches the official backtester exactly
python research/check_engine.py        # same check for all 3 baselines (ML pairs, distance, cointegration)
python research/01_diagnose.py         # ~10 s   gross vs net, exits, breakdowns, per-signal rule tests
python research/02_grid.py             # ~1 min  entry x stop and exit x timeout heatmaps
python research/03_variants.py         # ~10 min 28 one-at-a-time ideas on 2 pair sets, 1x and 2x costs
python research/04_meta_label.py       # ~1 min  better ML target (meta-labelling) + random controls
python research/05_select.py           # instant pick on train, confirm on validation, deflated Sharpe
# python research/06_second_look.py    # ALREADY RUN ONCE; it refuses to run again (see out/second_look/)
python research/07_summary_figure.py   # instant  the summary chart (reads saved results only)
```

Everything is deterministic (fixed seeds), so the outputs in `out/` should come back identical.

## Files

| File | What it does |
|---|---|
| `engine.py` | A copy of the shared backtester (`common/backtester.py`) with switches for the experiments: different z thresholds, cost-aware and regime entry rules, pair filters, beta-weighted or volatility-scaled legs, rolling or Kalman hedge ratios, half-life-based timeouts. **With every switch off it gives exactly the official results** (checked by `tests/` and `check_engine.py`). It reuses the shared `pair_zscore`, `signal_days`, `make_opp_id` and `compute_metrics`, so the maths is the team's. |
| `lib.py` | Loads the frozen data, defines each entry rule and pair filter, and writes every run to `out/variant_log.csv`. |
| `01_diagnose.py` | Replays every train and validation signal on its own (no portfolio limits) to split gross P&L from fees and borrow, and breaks results down by exit reason, gap size versus costs, half-life, z at entry, VIX, ETF group and year. Checks itself against the official baseline trades (match to the cent). |
| `02_grid.py` | Entry x stop and exit x timeout grids, as heatmaps for both periods. |
| `03_variants.py` | One idea at a time, grouped by family (trade rules, cost-aware entry, pair selection, hedging and sizing, regime filters, and two combos chosen after the first pass). |
| `04_meta_label.py` | Retrains the trade filter on train with a "profitable after costs" target instead of "converges", scores validation, and compares each model with 50 count-matched random filters. The frozen Phase IV model is only read, never refit. |
| `05_select.py` | The selection rule, the deflated Sharpe, and the train-versus-validation scatter. |
| `06_second_look.py` | The one labelled second look at 2024 to 4 Dec 2026. The pick it uses was pushed in commit `62f93cc` before it ran. |
| `07_summary_figure.py` | The summary chart for the slides (`figures/07_summary.png`). |
| `out/` | Every table the report quotes (CSV and Markdown), `variant_log.csv`, `selection.json`, `second_look/`. |
| `figures/` | Charts for the report and slides. |

## Definitions used in the report

- **Gross P&L**: profit before any costs. **Net P&L**: after the 0.05% trading fee on every buy and sell and
  the 1% a year borrow fee on the short leg (the frozen Rule 6 costs).
- **Expected gap**: `(|z| at entry - 0.5) x spread std x USD 1,000`, roughly the dollars a trade makes if the
  gap closes to the exit band. The round-trip fee is USD 2 (4 x 0.05% x USD 1,000).
- **Cost-aware entry (k x costs)**: only take a signal if the expected gap is at least k times the USD 2 fee.
- **Deflated Sharpe**: the probability that the strategy's true Sharpe is above what the best of N random
  tries would show by luck. Above 0.95 is convincing; ours are far below.
