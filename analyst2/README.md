# Analyst 2 trade filter

## Phase V final test (12 Dec 2026)

Lincoln froze the config and Phase IV artifacts before the one final test
campaign. It has been completed and saved under `results/phase5/`. Read
`results/phase5/FINAL_TEST_REPORT.md` and `handoff/PHASE_5.md` for the
protocol and results. The frozen filter returned −1.68% at 1× costs on the
2024–4 Dec 2026 test years, below cash and cointegration, and below the
count-matched random-filter average. `python -m analyst2.phase5` is a
one-shot command and refuses to run again while those results exist.
`python -m pytest` includes the Analyst 2 suite and passed 68 tests after
the campaign. The dashboard's screener reads the saved, historical snapshot;
it is not a live price feed.

## Phase IV integration (12 Dec 2026)

From the repository root, run `python -m analyst2.phase4` to regenerate the
training/validation opportunities, audit, logistic/XGBoost comparison, chosen
model and threshold, validation backtest, and SHAP chart. It uses only the frozen
`data/processed/` inputs and the shared `common/` maths and backtester. The
command never evaluates a test window. Feature lookbacks live in
`feature_config.json`; modelling candidates and the validation threshold grid
live in `model_config.json`. The locked trading rules come from
`common/config.yaml`.

Run `python -m pytest` for the repository suite and
`python -m pytest analyst2/tests` for the Analyst 2 suite. The current root
`pytest.ini` includes `analyst2/tests`.

Run `python -m analyst2.random_filter` for the 200 fixed-seed validation-only
random-score comparisons. This reads the saved Phase IV model result but does
not fit or alter the model or its threshold.

The Phase IV outputs are listed in `handoff/PHASE_4.md`. The old independent
starter below remains as a historical record of the scaffold; its synthetic
CSV runner does not represent the Phase IV or V results.

## Earlier independent scaffold

Prepared from Roles.pdf and Pairs_Trading_Project_Proposal(1).pdf, 11 December 2026.
This is an Analyst 2 development scaffold. No real data, production-trained model or strategy performance results are included.

## What is ready

Update: the auditor now reports valid completed counts by year/group/class and excludes all copies of duplicate opportunities. The development runner compares configurable logistic regression and XGBoost candidates, writes validation classification metrics, predictions and reloadable model bundles, and purges boundary-crossing outcomes. It refuses final-test rows. Streamlit mock pages implement the screener and news-tracker presentation with fictional inputs.

### Run the scaffold

Verification in the development environment: 16 tests passed; 2 integration tests skipped because XGBoost and Streamlit could not be installed from either available package-index route. Logistic training and artifact reload were exercised. XGBoost execution and Streamlit page rendering still need verification in an environment with those dependencies. All Python files passed compilation. Run the full suite after installation and require zero skips before treating both integrations as verified.

From the `analyst2` directory on branch `analyst2-data-audit`:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python demo_training.py --output demo_results
streamlit run dashboard.py
```

The demo output directory must be new. It contains synthetic classification results only. These cannot be used as project findings. Generated model artifacts are not committed. Only load joblib files you trust, since loading them can execute code.

For a future real CSV export using the agreed schema:

```bash
python model_pipeline.py development_opportunities.csv --output development_results
```

This runner deliberately does not produce a winning trading threshold or a final-test score. The 0.5 setting is a classification diagnostic only. Use the shared backtester through the callback contract in `portfolio_evaluation.py` for validation threshold comparisons. The callback must supply portfolio Sharpe after costs and executed-trade counts; no substitute ledger is implemented here.

### What changes when teammates finish?

| Area | Expected integration change |
|---|---|
| Column names | Edit `column_map` in model_config.json: upstream name → canonical name. Do not map outcome fields into features. |
| Feature construction | Implement calculations from shared price/spread outputs; current code consumes already-calculated features. Confirm proposed lookbacks and feature version. |
| Labels | Map the shared lifecycle to the agreed target. If profitability replaces convergence, both label validation and probability language require code changes. |
| Splits and model settings | Update model_config.json before validation/final-test freeze. |
| Portfolio evaluation | Implement a callback adapter to the Tech Lead's shared backtester. |
| Pages | Replace mock fixtures with saved API outputs, preserve missing/stale states, and move page functions into shared navigation if needed. |
| News | Add permitted source ingestion, LLM extraction, evidence validation and the approved action policy; the current page is a mock, not an LLM implementation. |

The audit rules, training-only preprocessing, chronological purging, model serialization, classification metrics and most page layout should be reusable if the agreed contract stays compatible. Exact zero-change integration cannot be guaranteed. Requirements specify compatibility ranges; freeze the complete environment with the Tech Lead before final experiments. The model report records key library versions and the input hash.

Current missing-value policy is strict: the audit rejects missing/nonfinite features. The imputer is inside the fitted pipeline to preserve training-only preprocessing, but is not permission to silently accept incomplete rows. Change that policy only after an explicit team decision.

- A proposed modelling-data contract and feature dictionary below.
- A runnable, standard-library CSV auditor in audit_dataset.py.
- An evaluation and integration protocol below.
- Synthetic tests that check the auditor, not the trading strategy.

Run `python -m unittest discover -s tests -v` from this folder.
Run `python audit_dataset.py opportunities.csv --cutoff 2021-01-01T00:00:00Z` to audit an export for a training cutoff. It prints JSON and exits with code 1 on blocking errors. The cutoff is exclusive. Do not include validation/test opportunities in that training export.

## Dependencies and decisions

Real opportunity generation, labels, training, threshold selection and strategy results must wait for the shared lifecycle and selected pairs. Roles.pdf explicitly assigns agreement on these interfaces before independent component implementation. This draft proposes interfaces; it does not settle team decisions.

Tech Lead must confirm spread definition; hedge ratio updates; equal-dollar sizing; exact entry/exit inequalities; next-open execution; timeout counting; window-end positions; repeated signals; overlapping positions; capacity; cost/dividend accounting; timestamp conventions; and train/validation/test boundaries.

Analyst 1 must provide eligible universes, cleaned and consistently adjusted prices including opens, selected pairs per formation window, selection dates, formation statistics, asset groups, and price provenance. VIX and SPY inputs need availability timestamps.

Two critical proposal ambiguities:

1. Convergence is not profitability. Under the proposed label, probability means convergence before stop/timeout, not profit after costs. Keep that display language unless the team explicitly changes the target. Store net P&L separately regardless.
2. Fees must be applied to actual traded notional on each leg. Adding four 0.05% rates does not by itself establish a portfolio-level round-trip percentage. The shared ledger supplies monetary costs and returns.

## Proposed CSV contract

One row per unfiltered entry opportunity, before the supervised model or portfolio capacity rejects it. IDs must distinguish formation windows and separate excursions; the Tech Lead defines deduplication. Outcomes should come from the same lifecycle as the backtester, even for hypothetical opportunities that were not executed in the filtered portfolio.

Required columns: opportunity_id, pair_id, window_id, asset_group, decision_time, feature_available_time, selection_time, formation_end, entry_time, exit_time, outcome_available_time, outcome, label, plus every feature below. Timestamps must contain a timezone and are compared as instants. `feature_available_time` is the latest actual availability of any input, not merely its observation date. Supporting per-feature provenance is still required: this single field cannot prove absence of leakage.

`outcome`: convergence, stop, timeout, or censored. Proposed convergence target: 1 for convergence, 0 for stop/timeout, blank for censored. A boundary liquidation, missing future prices, or incomplete horizon must not silently become a timeout. `exit_time` and `outcome_available_time` are blank for censored rows. Censored rows can be audited but cannot be used in supervised training.

Store additional traceability fields in the eventual export: ETF tickers, source snapshot IDs, feature version, strategy version, selection method, excursion ID, direction, exit reason, gross P&L, fees, borrow cost, net P&L, and whether the opportunity was actually executed. They are metadata or outcomes, not model inputs.

## Proposed feature dictionary — requires team agreement

All windows end at the decision close and use only data available then. Trading occurs at a subsequent open. No backward filling. Missing history is reported, not invented.

| Feature | Proposed definition | Input owner |
|---|---|---|
| zscore | Signed spread z-score from shared engine | Tech Lead |
| zscore_change_5d | Current z-score minus z-score five sessions earlier, calculated under the agreed spread convention | Tech Lead |
| half_life | Formation-period half-life in sessions, frozen at selection | Analyst 1 |
| spread_volatility_20d | Sample standard deviation of the last 20 daily spread changes | Shared spread series |
| correlation_stability | Sample standard deviation of the last 60 trailing-20-session return correlations; needs sufficient warmup | Analyst 1 prices |
| pair_age_sessions | Number of trading sessions since selection; zero on selection session | Calendar and selections |
| same_asset_group | 1 if both ETFs share the agreed group, otherwise 0 | Analyst 1 |
| vix | Most recent VIX observation available at decision time | Analyst 1 |
| spy_return_5d | Adjusted SPY close divided by close five sessions earlier, minus 1 | Analyst 1 |

These lookbacks operationalise unspecified proposal features and are suggestions, not approved strategy parameters. Correlation stability is undefined for constant-return windows. A pair spanning two groups needs a consistent breakdown category, such as `bonds__commodities`, rather than arbitrary assignment.

## Model and evaluation protocol

1. Audit each raw export. Review errors, missingness, duplicates, class balance, counts by year and group, and censored rows. Check several features manually against timestamped source data. The checker is a first gate, not a full leakage audit.
2. Use the proposal's 2012–2020 train, 2021–2023 validation and 2024–4 December 2026 test periods, subject to exact boundaries confirmed by the Tech Lead. Formation data may precede 2012. Assign opportunities by decision time and purge any training outcome unavailable at the training cutoff. Purge validation outcomes extending into the final-test period. Leave end-of-sample unresolved trades censored unless an agreed lifecycle determines an outcome.
3. Fit logistic regression with training-only imputation/scaling, then XGBoost or LightGBM. Keep feature order explicit. Use chronological folds inside training for any model development; fit transformations anew within each fold. Random forest is optional. Never use random train/test splitting.
4. Proposed initial search: logistic C in {0.1, 1, 10}; a small, documented tree search after the library is chosen. Compare ROC-AUC, precision and Brier score on held-out predictions. Report AUC as undefined for one-class data, and precision as undefined when no positives are predicted. Keep the same target and sample set for comparisons.
5. Proposed threshold grid: 0.3 to 0.8 in steps of 0.1. Select on validation strategy performance after costs through the shared backtester, with an agreed minimum-trade constraint and tie-break. Do not maximise classification accuracy or sum independent trade P&Ls to choose it. Capacity and overlapping positions affect portfolio results.
6. Freeze model, feature definitions, threshold, strategy, data snapshots and code revision before final test. Record whether final training retains the original train set or refits through validation; any refit/calibration protocol must be agreed before testing and preserve threshold meaning. Do not silently refit after selecting a threshold.
7. Compare cash, distance selection, cointegration-only selection, ML pair selection without filtering, and the full filtered strategy. Add SPY for context. Use identical dates, ledger, execution, capacity, capital and costs. Cash yield and Sharpe risk-free convention must be explicit.
8. Run base, 2x and 4x costs. Specify whether both transaction and borrowing rates scale (proposed: both). Do not retune on test under each cost scenario. Report total return, annualised daily Sharpe, maximum drawdown, win rate, executed trade count, holding sessions, SPY correlation, ROC-AUC, precision and Brier. Include exposure and rejected opportunity counts to explain differences.
9. Break down prediction metrics by decision year and group. Define trade breakdown year separately, e.g. exit year. Group strategy returns require attributable capital/ledger outputs: do not pretend overlapping individual returns form a portfolio equity curve. Record one-class and small-sample limitations. Post-selection mean-reversion checks are retrospective evaluation only, never features.
10. Produce SHAP explanations with training-only background data after the model is available. Inspect winners, losers, stops and timeouts. Explain predictive associations without causal claims. Save model/preprocessor, feature order, target semantics, threshold, training cutoff, versions and evaluation outputs for inference.

## Screener and news tracker contract

The screener should consume saved API outputs: pair/window IDs, as-of timestamp, z-score, half-life, probability (nullable before training), target definition, status, stale-data flag and model version. Display missing probabilities as unavailable, never zero. Watching/open/closed are position states from the engine; filter eligibility is a separate field. Stale data pauses new entries under the shared policy.

The news tracker can be designed now, but source selection needs verified access and usage rights. Do not implement scraping or spend API credits before those are settled. Proposed input: article ID, source, URL, title, publication time, first-seen time, ETF mapping, and permitted text. Preserve both timestamps, deduplicate, and require evidence links for every alert. Treat article content as untrusted input. Proposed output: affected pair, evidence IDs, short explanation, confidence, generated time, model/prompt version, and review status. Reject references to nonexistent evidence. A potential relationship break is a review flag, not proof.

Proposed initial policy is warning-only pending Tech Lead agreement. Do not autonomously change positions. Use historical interventions only with an authentic point-in-time archive, including first availability. Otherwise present this as a forward-running feature separate from historical backtests. No news provider or LLM has been connected in this starter.

## First integration handoff

Request one small real export of selected pairs and opportunities, plus the strategy specification and backtester function signature. Adapt this draft schema to the agreed project conventions, verify five example lifecycles manually, then implement feature calculations and the model pipeline. Add the two dashboard pages once the API output is agreed. No model training or final-test run should be represented as completed yet.
