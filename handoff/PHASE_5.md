# Phase V hand-off: frozen final test (Qingya)

**Status:** final-test campaign completed once on `codex/phase-v`; ready for
Lincoln's review and PR merge. The frozen filter failed the cash and
cointegration benchmarks. See `results/phase5/FINAL_TEST_REPORT.md` for the
full methods, metrics and limits.

## What was built

`analyst2/phase5.py` verifies the frozen config, model, feature order and
threshold, then loads the saved Phase IV XGBoost pipeline. It generated test
opportunities, scored them without training, and used `common.backtester` for
the filtered strategy, unfiltered ML pairs, distance, cointegration and cash
at 1×, 2× and 4× costs. It also ran the Phase IV count-matched random-filter
check with 200 fixed seeds, produced year and group breakdowns, classification
metrics, SHAP charts and a saved-data screener. No test result was used to
choose or change a setting. The script guards against a second campaign.

The historical screener in `analyst2/dashboard.py` now reads the real frozen
snapshot instead of fictional rows. The news page remains a forward-looking
demo, clearly labelled as such.

## Results

The **2024–4 Dec 2026** filtered portfolio returned **−1.68%**, Sharpe
**−0.506**, max drawdown **−2.97%**, on **31 trades** at 1× costs. Cash returned
**0%**, cointegration-only **+1.55%**, distance **−5.42%** and the same ML pairs
unfiltered **−7.43%**. The filter was below cash and cointegration. Its loss
was smaller than unfiltered ML pairs, but it traded far less often.

The 200 count-matched random filters averaged **30.67 trades**, **−0.80%
return** and **−0.263 Sharpe**; **71.5%** beat the frozen model return. The
test-period ROC-AUC was **0.511** over 398 ML opportunities. At 2× and 4×
costs, the filtered returns fell to **−2.45%** and **−4.00%**. The project
should report that the final test did not establish a model edge, rather than
promoting the positive validation result.

## How to check it worked

From the repository root, run `python -m pytest` (68 passed on 12 Dec 2026).
Inspect `results/phase5/manifest.json` for frozen hashes and test boundaries,
`strategy_summary.csv` for all 15 strategy/cost combinations,
`random_filter_runs.csv` for 200 seeds, and the per-strategy trades/equity
files. `analyst2/tests/test_phase5.py` checks the frozen inputs, year and group
breakdowns, and the one-shot guard. **Do not rerun `python -m analyst2.phase5`:**
the final campaign is already saved and the command refuses an existing output
directory.

## How the next person uses it

**Lincoln:** review the negative result and methods in the report, check the
test suite, and merge the Phase V PR if accepted. Phase VII can consume
`results/phase5/strategy_summary.csv`, figures and the screener snapshot in
the final app and slides. Label the screener as frozen at 4 Dec 2026; it is
not a live signal feed. Present the random comparison alongside the filtered
result and avoid any claim of demonstrated model skill. Keep the frozen config,
model, feature order and threshold unchanged.

## Choices made

- Applied the Phase IV random count ratio to test-trade count before looking
  at random-run returns: 34 eligible random signals gave about 31 executed
  trades per run. This preserves the precommitted comparison method despite
  portfolio overlap.
- Reported calendar-year **portfolio** returns and group **trade P&L**
  separately; aggregating group P&L into group returns would be misleading.
- Used SHAP to describe the frozen model, not to infer causes or select new
  features. The screener is a saved historical snapshot with entries disabled.
- Kept every negative cost and random-comparison result; no retraining,
  threshold change, new data download or second final run followed.

## Open questions

The filter's ranking did not outperform a count-matched random selection on
this test. The final presentation should make that limitation prominent.
Further research could study whether pair selection, costs or features explain
the failure, but it would be a **new exploratory study** and cannot revise
this frozen final-test result.
