# Phase IV validation report — 12 Dec 2026

This is **development and validation only**. No 2024+ test window was evaluated.
The model estimates the probability that the spread converges before a stop or
timeout, **not** the probability of profit.

## Opportunity audit

The frozen selected-pair file produced 33,053 two-sigma crossings in the 2012–2023
trading windows, before any portfolio capacity or model filter. There were no
duplicate opportunity IDs, missing/non-finite feature rows, or outcomes crossing
a split cutoff. The complete year/group/label counts are in `dataset_audit.json`.

| Method | Train opportunities | Validation opportunities |
|---|---:|---:|
| PCA + OPTICS selected pairs (`ml`) | 1,013 | 394 |
| Distance | 1,896 | 666 |
| Cointegration-only | 20,773 | 8,311 |

For the `ml` pair opportunities used to train the classifier, 224/1,013 (22.1%)
converged in training and 99/394 (25.1%) converged in validation. These are
opportunity labels, not net winning trades. Window-end exits are labelled zero.

## Model and threshold choice

Logistic regression (C = 0.1, 1, 10) and XGBoost (depth 2, 3; 50 trees)
were fitted on 2012–2020 `ml` opportunities only. The candidates and threshold
grid (0.3 through 0.8) are recorded in `analyst2/model_config.json`.
Validation after-cost portfolio Sharpe was measured through
`common.backtester.run_backtest`.
The existing Analyst 2 threshold interface requires at least 20 executed
validation trades so a four-trade result cannot determine the model. Within that
rule, **XGBoost depth 3 at threshold 0.30** had the highest Sharpe.

On the 394 validation opportunities, the selected model's ROC-AUC was **0.576**,
Brier score **0.191**, and precision at the trading threshold **28.3%**.
Precision at the scaffold's diagnostic 0.50 cutoff was **22.2%**. These are
modest classification results. Full candidate metrics and each threshold's
backtest are in `model_comparison.csv` and `threshold_sweep.csv`.

| Validation strategy, 1× costs | Sharpe | Total return | Max drawdown | Executed trades |
|---|---:|---:|---:|---:|
| Filtered PCA + OPTICS pairs | +0.215 | **+0.70%** | −1.38% | 27 |
| Same pairs, no filter | −0.120 | −1.00% | −5.25% | 157 |
| Cash | 0 | 0.00% | 0.00% | 0 |

The filtered validation portfolio returned more than the unfiltered strategy
and cash, but that alone does not establish model skill: it took far fewer
trades. This is the period used to choose the model and threshold, so it is
**not an unbiased final result**. With the
20-trade minimum removed, the best-Sharpe choice was driven by only four trades;
we rejected that as too fragile. The final test must stay untouched until Lincoln
freezes `common/config.yaml` and gives the Phase V go-ahead.

## Count-matched random filter

We replaced the model probability for **every one of the 394 validation
signals** with a fixed-seed uniform random score, selected the top 30 scores,
and used the same shared backtester at 1× costs. A count-only pilot chose 30
eligible signals to yield roughly the model's 27 executed trades; it did not
use returns to choose the count. We repeated this for 200 consecutive integer
seeds starting at 20261212. The complete runs and code are in `random_filter_runs.csv`
and `analyst2/random_filter.py`.

| Validation filter | Mean return | Mean Sharpe | Mean executed trades | Random runs beating model's +0.70% |
|---|---:|---:|---:|---:|
| Model | +0.70% | +0.215 | 27 | — |
| 200 random filters | **+0.66%** | **+0.232** | **27.1** (range 23–30) | **48%** (96/200) |

The random filters performed almost as well as the model at the same trade
count. The validation improvement over trading every signal is therefore
consistent with **trading less**, and does not show a distinct model edge.
This differs from Lincoln's quick estimate (+1.0%, about 60% beating the
model); its exact sampling procedure was not specified. The fixed-seed,
count-matched procedure above is the reproducible result for this PR. Phase V
must repeat this comparison on the
sealed test years without retuning the model or threshold.

## SHAP and limits

`shap_importance.png` and `shap_importance.csv` explain the selected XGBoost
model on at most 200 validation opportunities, with a training-only background.
The values are on the model's log-odds scale. Days since window start,
formation half-life, spread standard deviation, 60-day correlation, and SPY's
20-day return had the largest mean absolute influence. SHAP describes model
associations; it does not establish why a trade converged.

Signals from the same pair can overlap as labelled opportunities, so the 394
validation labels are not independent. The portfolio backtest still applies
the shared slot, concentration, stop, cost and next-open rules. The saved
probability is **convergence**, which can still yield a net loss after costs.
