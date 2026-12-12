# Phase IV hand-off: ML trade filter (Qingya, B3 Steps 0–4)

**Status:** built and tested on `codex/phase-iv`; ready for Lincoln's review and
merge into `main` (CP4). **No final-test window has been evaluated.**

## What was built, in plain English

1. `analyst2/opportunities.py` finds every fresh two-sigma crossing for the
   selected `ml`, distance and cointegration-only pairs in train/validation.
   It uses the shared `pair_zscore`, `signal_days`, `first_exit` and `make_opp_id`
   functions. Each row records the signal, features known by that close, and
   whether the gap converged before stop/timeout. The 2024+ test rows are
   rejected by default.
2. `analyst2/phase4.py` audits those rows, fits logistic regression and XGBoost
   on training `ml` opportunities, compares candidates and thresholds through
   the shared validation backtester after costs, and saves the selected model,
   threshold, feature order and probabilities.
3. A SHAP importance chart explains the fitted model on validation signals.
   The earlier Analyst 2 scaffold, checker, threshold helper and tests remain
   available. The mock dashboard is still a mock until Phase V.

## Results

The complete report is `results/phase4/VALIDATION_REPORT.md`. There were
**33,053** train/validation opportunities across the three methods, with zero
duplicate IDs, missing feature rows or boundary-crossing outcomes. The `ml`
classifier used **1,013** training and **394** validation opportunities.

The chosen XGBoost depth-3 model uses probability threshold **0.30**. Its
validation ROC-AUC was **0.576**, Brier score **0.191**, and precision at that
threshold **28.3%**. The filtered portfolio earned **+0.70%** after costs,
Sharpe **+0.215**, and max drawdown **−1.38%** from **27 trades**. The same
pairs without the filter lost **1.00%** from 157 trades; cash returned 0%.
The count-matched random-filter check averaged **+0.66% return** and **+0.232
Sharpe** over 200 fixed-seed validation runs, with **27.1 executed trades** on
average. **48%** of random runs returned more than the model's +0.70%.
The improvement over trading every signal is consistent with trading less;
the validation data do not show a distinct model edge. The result has not
been checked on the sealed test years.

## Files produced

| File | Purpose |
|---|---|
| `results/opportunities.parquet` | All 2012–2023 crossings, features, labels and lifecycle exits |
| `results/predictions.parquet` | `opp_id`, `prob` for complete `ml` train/validation opportunities |
| `models/trade_filter.joblib` | Fitted XGBoost pipeline; load only from this trusted repo |
| `models/threshold.json`, `models/features.json` | Frozen Phase IV threshold, target meaning, feature order and lookbacks |
| `results/phase4/dataset_audit.json` | Actual counts by year, group and label, plus missingness and duplicates |
| `results/phase4/model_comparison.csv`, `threshold_sweep.csv` | Candidate metrics and every validation threshold backtest |
| `results/phase4/validation_trades.parquet`, `validation_equity.parquet`, `validation_summary.json` | Shared backtester output |
| `results/phase4/shap_importance.csv`, `shap_importance.png`, `VALIDATION_REPORT.md` | Explanation and readable report |
| `analyst2/random_filter.py`, `results/phase4/random_filter_runs.csv`, `random_filter_summary.json` | Reproducible 200-seed count-matched validation comparison |

## How to check it worked

```bash
python -m analyst2.phase4          # regenerate train/validation outputs only
python -m analyst2.random_filter   # 200 fixed-seed validation-only random comparisons
python -m pytest                   # 37 passed on 12 Dec
python -m pytest analyst2/tests    # 24 passed on 12 Dec
```

The default root `pytest.ini` currently collects only `common/tests` and
`analyst1/tests`, so the Analyst 2 command is separate. The Phase IV tests
compare all 566 executed unfiltered ML trades across training and validation
against the saved opportunity label, exit reason and exit date. Every one
matched. Another test changes future ETF, SPY and VIX values after a signal
and confirms that signal's feature values do not change.

## How the next person uses it

**Lincoln:** review this PR and the diary, then merge CP4. Freeze
`common/config.yaml` only after accepting the Phase IV choices. **Qingya,
Phase V:** wait for Lincoln's exact “config frozen, go.” Then load the saved
`models/trade_filter.joblib`, `threshold.json`, and `features.json`; do not
retrain or retune. The opportunity builder has an explicit `include_test=True`
opt-in for the single final run. Apply the model to test opportunities and run
the shared backtester with `include_test=True` once for the filtered portfolio
and baselines. Run the **same count-matched random-filter comparison on the test
years** with fixed seeds, reporting its mean return, mean Sharpe and share
beating the frozen model. Add 2× and 4× costs, year/group breakdowns, SHAP
charts and the real saved-data screener, then write `handoff/PHASE_5.md` and
diary entries.

## Choices made

- The B3 feature lookbacks are in `analyst2/feature_config.json`: z change over
  5 sessions, correlation over 60, stability as the standard deviation of
  trailing 20-session correlations over 60 sessions, and SPY return over 20.
  Formation half-life and spread standard deviation remain fixed from pair
  selection. Strategy thresholds and costs come from `common/config.yaml`.
- Same-day close features are available at the close signal; no future prices
  enter a feature. Missing features are audited rather than filled in the
  source table. No rows were missing in this frozen snapshot.
- The existing threshold helper's 20-executed-trade minimum was retained and
  Lincoln confirmed it in his PR review.
  A validation-only check with no meaningful minimum selected a four-trade
  result, which was too fragile. Details are in `docs/DIARY.md`.
- Window-end exits are negative labels. Every crossing is kept before
  portfolio limits; the backtester later applies capacity and stop blocking.
- The random comparison keeps 30 randomly scored validation signals per run,
  resulting in 23–30 executed trades (27.1 on average), matching the model's
  27 closely. Seeds and every run are saved for reproduction. The count-only
  pilot did not choose its setting from returns.

## Known issues and open questions

- The 0.70% validation gain is small, was selected on those same years, and is
  comparable to count-matched random filtering. It does not establish model
  skill over simply trading less.
  The final test may fail to beat cash or the unfiltered pairs; report it
  honestly and do not change settings afterward.
- The 20-trade minimum is a modeling guard from the earlier scaffold, not one
  of the seven locked trading rules. Lincoln confirmed that it should stay.
- Opportunities from one pair may overlap, so classification sample sizes
  overstate the number of independent market episodes.
- The screener and news tracker are still fictional demos. Phase V must replace
  the screener's mock data with saved real results; news stays demo-only and
  must never affect historical trades.
