# Phase V final test: frozen trade filter

**Decision:** The frozen ML filter did not clear the final test. At standard
costs it returned **−1.68%**, below cash (**0%**) and the cointegration-only
baseline (**+1.55%**). Count-matched random filters also did better on average.
The positive validation return must not be presented as evidence of a reliable
model edge. These are research backtests, not live returns or a trade recommendation.

## Protocol

Lincoln merged Phase IV and froze `common/config.yaml`, the model, feature
order, and probability threshold before the final run. `analyst2/phase5.py`
verified their frozen hashes and loaded the saved XGBoost depth-3 pipeline. It
made no fit or threshold-selection call. The **single final-test campaign**
evaluated all six test windows, from **2 Jan 2024 to 4 Dec 2026**, using only
`data/processed/` and the shared opportunity and backtest functions. The
threshold remained **0.30**. After saving this campaign, the command refuses
to run again while `results/phase5/` exists.

The backtests start with **$10,000**. Returns and Sharpes below are portfolio
metrics from the shared backtester, after its transaction and borrow costs.
"ML unfiltered" trades the same selected ML pairs without using model scores;
distance and cointegration use their own Phase II selected pairs. Their signal
counts, exposures and pair sets differ, so they are reference strategies rather
than controlled estimates of the filter's causal benefit.

## Standard-cost results

| Strategy | Return | Sharpe | Max drawdown | Executed trades |
|---|---:|---:|---:|---:|
| Cash | 0.00% | 0.000 | 0.00% | 0 |
| Distance | −5.42% | −4.215 | −5.42% | 232 |
| Cointegration only | +1.55% | +0.103 | −12.76% | 651 |
| ML pairs, unfiltered | −7.43% | −0.804 | −10.21% | 167 |
| **ML pairs, frozen filter** | **−1.68%** | **−0.506** | **−2.97%** | **31** |

The filter lost **$167.95** on the $10,000 account, including **$62.27** in
transaction fees and **$14.93** in borrow costs. Its trade win rate was
**32.3%**; exits were 13 stops, 10 timeouts and 8 convergences. Its correlation
with SPY daily returns was **−0.028**. It lost less than trading every signal
from the same ML pair set, but that comparison changes the trade count from
167 to 31 and does not demonstrate ranking skill.

## Count-matched random filter

We repeated the Phase IV random-score method on the 398 test-period ML
opportunities with 200 fixed seeds, starting at 20261212. Before reading any
random-run returns, we applied the Phase IV count ratio: 30 eligible validation
signals produced 27 executed model trades, so 31 model test trades imply
`round(31 × 30 / 27) = 34` random eligible signals per run. Portfolio overlap
means the random runs executed **26–34 trades**, averaging **30.67**.

Their **mean return was −0.80%** and **mean Sharpe −0.263**. **143 of 200
(71.5%)** returned more than the frozen filter's −1.68%. The model was also
below the random-filter average by **0.88 percentage points**. This is a
finite-sample diagnostic, not a significance test, but the final data give no
support for model probability ranking over random selection at a similar
trade count. Every random run used the shared backtester at 1× costs; seed,
executed count, return and Sharpe are in `random_filter_runs.csv`.

## Cost stress

Costs were multiplied using the frozen multipliers from `common/config.yaml`;
signals, model and threshold stayed fixed. All strategies were rerun inside
the same final-test campaign.

| Strategy | 1× return | 2× return | 4× return |
|---|---:|---:|---:|
| Cash | 0.00% | 0.00% | 0.00% |
| Distance | −5.42% | −11.02% | −22.21% |
| Cointegration only | +1.55% | −14.37% | −46.22% |
| ML pairs, unfiltered | −7.43% | −11.58% | −19.88% |
| ML pairs, frozen filter | −1.68% | −2.45% | −4.00% |

The filter's 2× and 4× Sharpes were **−0.736** and **−1.178**. Its smaller
cost sensitivity than the higher-frequency baselines reflects fewer trades;
it does not rescue its negative standard-cost result.

## Where the filter struggled

| Calendar year | Return | Executed trades |
|---|---:|---:|
| 2024 | −1.55% | 12 |
| 2025 | −0.31% | 10 |
| 2026 through 4 Dec | +0.18% | 9 |

The **398** test ML opportunities had ROC-AUC **0.511**, Brier score **0.169**
and precision **27.9%** at the frozen threshold. These classification metrics
measure convergence labels across opportunities, not portfolio performance.
The saved `classification_by_year_group.csv` supplies the finer breakdown.

Group results are **net trade P&L**, not independent portfolio returns: sector
11 trades/**−$109.42**, mixed broad + sector 6/**−$42.85**, country
4/**−$9.41**, bond 7/**−$5.05**, and broad 3/**−$1.21**. The year and group
samples are small and should not be used to select a new rule after this test.

## Explanations and screener

The saved SHAP charts use a reproducible sample of up to 200 test
opportunities. Highest mean absolute SHAP values were days since window start,
spread standard deviation, 60-day correlation and formation half-life. SHAP
explains the frozen model's predictions in log-odds; it does not show that
these features caused profits or convergence.

`screener.csv` is a **historical snapshot as of 4 Dec 2026** from the frozen
prices, selected pairs and model. It contains 20 selected ML pairs; 12 are
stretched and 12 retain a probability from the last active crossing. All
entries are marked unavailable because this is the end of the saved trading
window. The probability is for convergence after that earlier signal, not a
profit forecast or a fresh order. `analyst2/dashboard.py` displays this real
saved-data screener and labels it as historical. Its news page remains a demo.

## Reproducibility and limits

`manifest.json` records the test dates, input hashes, frozen model and threshold.
`strategy_summary.csv` and each strategy/cost directory hold the complete
metrics, trades and equity. `equity_curves.png`, `shap_importance.png` and
`shap_distribution.png` are presentation figures. The same sample was used
for comparison, with **735 trading days** across six test windows. No new data
were downloaded, no test-period observations were used to tune the model, and
the frozen artifacts were not edited. The root suite passed **68 tests** on
12 Dec 2026. The final campaign should not be rerun or tuned to improve this
outcome.
