# ETF Pairs Arbitrage: Learning Guide

12 Dec 2026 · Lincoln You (Tech Lead), with Lincoln's Claude

> Plain-English learning guide for the team. Editable copy: the shared Claude Doc. Rebuild every chart with `python -m scripts.presentation_figures`.

## The project on one page

**Our result in one sentence:** we built a full, leak-checked ETF pairs-trading system with an ML trade filter, and its one final test (2024 to 4 Dec 2026) lost 1.68% while cash made 0%, so we then diagnosed why: the price gaps we trade are too small to pay the trading fees.

This guide is for the three of us (Lincoln, Qingya, Syahid) to understand every part of the project well enough to present it and answer any judge's question. Each phase follows the same four parts:

1. **What we did:** the steps, in order.
2. **Concepts in plain English:** every technical term, explained as if to a friend.
3. **Our thought process:** the choices we faced, what we picked, and why.
4. **What came out:** the numbers and charts the phase produced.

Every chart named here is rebuilt from our saved files by one script (`python -m scripts.presentation_figures`), and the files live in `docs/figures/guide/` in the repo.

### The idea in 30 seconds

Some ETFs move almost in step, such as two oil funds (XLE and XOP). When the gap between their prices stretches unusually wide, history says it tends to close again. So we **buy the one that fell behind and short the one that ran ahead**, with USD 1,000 on each side. If the gap closes, we profit, whichever way the whole market moves. That is **statistical arbitrage with pairs**. Our twist: a machine-learning **trade filter** decides which of these bets are worth taking.

### The pipeline

Chart 0.1: The pipeline (`00_pipeline.png`)

![00_pipeline](figures/guide/00_pipeline.png)

| Phase | Owner | Question it answers | Main output |
| --- | --- | --- | --- |
| I. Data | Lincoln | What do we trade, and over which dates? | 100 ETFs, prices 2011 to 4 Dec 2026, frozen once; 30 rolling windows |
| II. Pair selection | Lincoln's Claude (for Syahid) | Which ETFs truly move together? | About 15 pairs per window from PCA + OPTICS + a 4-rule screen |
| III. Backtester | Lincoln | What would those trades have earned after costs? | One shared simulator; baseline scoreboard |
| IV. Trade filter | Qingya | Can ML pick the bets that will work? | Frozen XGBoost model and threshold, chosen on 2021-23 |
| V. Final test | Qingya | Does it work on years nobody touched? | One run on 2024 to Dec 2026: -1.68% |
| VI. App pages | Syahid | How do we show the method? | Universe map, pair explorer, heatmap |
| VII. Ship | Lincoln | Is it honest, checked and live? | Leakage tests, t-stats, live Streamlit app |
| Research | Lincoln's Claude | Why did it lose, and what would fix it? | Diagnosis and 87 tested variants |

### The headline numbers (final test, 1x costs)

Chart 0.2: Final test returns (`00_headline_final_test.png`)

![00_headline_final_test](figures/guide/00_headline_final_test.png)

- **Cash:** 0%. **Cointegration only:** +1.55%, but -14.4% when costs double. **Our ML filter:** -1.68% (Sharpe -0.51, 31 trades). **200 random filters with the same trade count:** -0.80% on average, and 72% of them beat our model.
- **No strategy's return is statistically above zero** in any period (largest t-stat 0.62).
- **The diagnosis:** our pairs earn about USD 2 to 5 per trade before costs, and costs take about USD 2.50.

### The story we tell

**Build** a careful system, **find** weak alpha in an honest final test, **diagnose** where the money goes, **optimise** without fooling ourselves, and **report** an honest negative result with a clear path forward. Judges reward a team that knows exactly why its strategy fails more than one with a pretty number it cannot defend.

## Phase I: data and foundations (Lincoln)

**In one line:** we picked 100 liquid US ETFs, downloaded their prices once, froze them in the repo, and wrote the one rulebook and the one set of maths that every later phase uses.

### What we did

1. Chose **100 ETFs in five groups**: 34 sector, 26 country, 16 broad market, 14 bond, 10 commodity.
2. Downloaded **adjusted** open and close prices plus the VIX from Yahoo Finance, **once**, for 3 Jan 2011 to 4 Dec 2026 (4,005 trading days), and committed them to `data/processed/`.
3. Cut history into **30 rolling windows**: 12 months to learn a pair (formation), then 6 months to trade it, rolling forward 6 months each time. 18 train windows (trading 2012-20), 6 validation (2021-23), 6 test (2024 to Dec 2026).
4. Wrote `common/config.yaml` (every number in the 7 rules), `common/spread.py` (the spread and z-score maths) and 17 automatic tests.

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| ETF | A fund that trades like a single stock but holds a basket, such as "all S&P 500 companies" or "gold". | Baskets move more smoothly than single stocks, so pairs are steadier. |
| Adjusted price | The price corrected for dividends and splits, so a chart shows the true total return. | Without it, a dividend payout looks like a sudden price drop and fakes a signal. |
| Frozen dataset | Download once, save, and everyone loads the same file. | Three separate downloads would give three slightly different answers. |
| Formation window | The 12 months we look at to decide if two ETFs are a pair and to measure their normal gap. | All fitting happens here, so trading never uses information it could not have had. |
| Trading window | The next 6 months, where the rules are applied with the fitted numbers locked. | This is what makes the backtest "out of sample". |
| Rolling windows | Slide the 12+6 month block forward 6 months at a time. | Pairs that worked in 2012 may not work in 2020, so we re-pick every half-year. |
| Train / validation / test split | Train = learn. Validation = choose settings. Test = one final, untouched exam. | If you choose settings on the test years, the test stops being a test. |
| Survivorship bias | Only studying funds that still exist today, which quietly drops the failures. | We left out closed funds (such as RSX, Russia); we name this as a limitation. |
| Look-ahead bias (leakage) | Accidentally using tomorrow's data to make today's decision. | The single biggest way backtests lie. Our rules and tests are built to prevent it. |

### Our thought process

- **One frozen download, one rulebook.** *Challenge:* three people downloading data and coding rules separately would never agree to the cent. *Chose:* only Lincoln downloads, once; every number lives in `common/config.yaml`; everyone imports the same maths. *Why:* labels, the backtester and the app then agree exactly.
- **100 ETFs, near-twins kept on purpose.** We kept funds that track the same index (SPY, IVV and VOO all hold the S&P 500) because they show exactly why a naive method fails (Phase II and III).
- **Equal-dollar legs.** *Tried:* equal dollars (USD 1,000 each side) against beta-weighted sizing. *Chose:* equal dollars, as the approved proposal said; simple to check by hand. *Rejected:* beta-weighting, as future work. (The research later showed beta-weighting does worse, see the Diagnose and optimise chapter.)
- **Big moves kept, not deleted.** Some 2026 one-day moves are huge (SLV -29% on 30 Jan 2026). We flagged them instead of removing them, because deleting inconvenient data is its own bias.

### What came out

| Output | Value |
| --- | --- |
| ETFs | 100 (94 to 100 usable per window; 6 late starters sit out early windows) |
| Trading days | 4,005 (3 Jan 2011 to 4 Dec 2026) |
| Windows | 30: 18 train, 6 validation, 6 test |
| Missing or bad prices | None after each fund's start date |
| One-day moves above 15% | 65, listed for review (largest: March 2020 oil crash) |

Chart 1.1: The universe and how many ETFs each window uses (`01_universe.png`)

![01_universe](figures/guide/01_universe.png)

Chart 1.2: The 30 rolling windows (`01_windows.png`)

![01_windows](figures/guide/01_windows.png)

Chart 1.3: Why we work with returns, not prices (`01_prices_vs_returns.png`). Prices wander, but the daily returns of XLE and XOP move together with a correlation of 0.95.

![01_prices_vs_returns](figures/guide/01_prices_vs_returns.png)

## Phase II: pair selection (built by Lincoln's Claude for Syahid)

**In one line:** in each window we group ETFs that behave alike (PCA + OPTICS), then test only pairs inside a group with a strict 4-rule screen, which turns about 4,836 possible pairs into about 15 real ones.

### What we did

1. **Checked data quality** for every window (no gaps, no bad prices, at least 94 ETFs per window).
2. **PCA fingerprints:** for each formation year, turned prices into daily returns, standardised them, and ran PCA with 5 components. Each ETF's 5 loadings are its fingerprint.
3. **OPTICS clustering** grouped ETFs with similar fingerprints. About a third of ETFs fit no group and are never paired.
4. **The 4-rule screen**, on pairs inside a cluster only: (a) Engle-Granger cointegration p-value below 0.05, (b) half-life of 1 to 60 days, (c) at least 12 crossings of the mean, (d) positive beta.
5. **Two baselines** for comparison: *distance* (the 20 pairs whose rescaled prices stayed closest, the textbook method of Gatev et al., 2006) and *cointegration only* (the same screen on every possible pair, no clustering).

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Daily return | Today's % change in price. | Prices drift; returns are comparable across funds and across time. |
| PCA (principal component analysis) | Finds the few hidden "themes" that drive most daily moves, like "the whole market", "rates", "oil". | Five themes explain 77% of all daily movement on average, so each ETF can be summarised by 5 numbers. |
| Loading / fingerprint | How strongly one ETF reacts to each theme. | ETFs with similar fingerprints behave alike. |
| Clustering | Grouping things that are close together. | We only pair ETFs within a group, which removes nonsense candidates. |
| OPTICS | A clustering method that finds dense groups and leaves loners out ("noise"). | Unlike k-means, it does not force every ETF into a group. |
| Silhouette score | A 0-to-1 score for how tight and well separated the groups are. | OPTICS scored 0.58, against 0.56 for DBSCAN and 0.45 for k-means. |
| Cointegration | Two prices that wander but are tied together, like a dog on a leash: they can drift apart, but not for long. | This is the property a pairs trade bets on. Correlation alone is not enough. |
| Engle-Granger test, p-value | Fit a line between the two log prices, then test whether the leftover gap keeps returning to zero. p < 0.05 means "unlikely to be chance". | Our main statistical filter. |
| Hedge ratio (beta) | How many units of ETF 2 move with one unit of ETF 1, from the fitted line. | A negative beta means they move in opposite directions: not a hedge. |
| Spread | The gap: ln(price 1) - beta x ln(price 2) - alpha. | This is the thing we trade. |
| Half-life | How many days it takes for half of a gap to close, on average. | Too fast (under 1 day) = not tradeable after fees; too slow (over 60) = capital stuck. |
| Mean crossings | How often the spread crossed its average in the formation year. | Few crossings = the gap rarely closes, so it is not a reliable pair. |
| Multiple testing | Run enough tests and some pass by pure luck. At a 5% bar, 1 in 20 random pairs "passes". | Testing 4,836 pairs lets about 240 flukes through per window. |

### Our thought process

- **Why cluster first? Multiple testing.** *Challenge:* the cointegration-only baseline runs about 4,836 tests a window, so about 240 pairs pass by luck alone, such as long bonds (TLH) against oil drillers (XOP). *Chose:* cluster first, which cuts the tests about 30-fold to 158. 83% of our kept pairs come from the same ETF group, against 27% without clustering. *Honest surprise:* the pass rate inside clusters (9.4%) is only a little higher than across all pairs (8.2%). Clustering's value is removing nonsense candidates, not making the test easier to pass.
- **Settings chosen on training windows only.** 5, 6, 8 and 10 PCA components all gave 14 to 17 kept pairs and a 9% to 10% pass rate, so we took the simplest (5). OPTICS min\_samples 3 gave sensibly sized groups. Nothing was tuned on validation or test years.
- **OPTICS over DBSCAN and k-means.** OPTICS gave the tightest groups and needed the fewest tests (158 against 542 and 641). k-means forces every ETF into a group, including loners.
- **The positive-beta rule (Lincoln's decision, 12 Dec).** *Challenge:* 1 in 5 cointegration-only pairs had a negative beta. With equal-dollar legs, buying one and shorting the other then *doubles* the market bet. *Chose:* a fourth rule, beta must be positive. *Effect:* it removed 8 of 461 of our pairs and 2,313 of 11,857 cointegration-only pairs. *Honest result:* validation returns got slightly worse (our pairs -0.5% to -1.0%). We kept the rule anyway because it makes the strategy what it claims to be. We did not pick rules by which one scored best.
- **Distance baseline kept textbook.** It always picks near-twins (SPY/IVV, GLD/IAU, AGG/BND) whose gaps are smaller than the fees. We could have "fixed" it by dropping twins, but a yardstick you quietly improve is no longer a fair yardstick. Its weakness is a finding: "closest prices" is not "a gap worth trading".

### What came out

| Method | Pairs tested per window | Pairs kept per window | Kept pairs from the same ETF group |
| --- | --- | --- | --- |
| PCA + OPTICS + screen (ours) | 158 | 15 | 83% |
| Cointegration only | 4,836 | 318 | 27% |
| Distance (top 20) | 4,836 ranked, 0 tests | 20 | 99% |

Across 30 windows: 453 of our pairs, 9,544 cointegration-only pairs, 600 distance pairs. Files: `results/pairs/selected_pairs.csv`, `candidates_all.csv.gz`, `clusters.csv`.

Chart 2.1: PCA variance explained (`02_pca_variance.png`)

![02_pca_variance](figures/guide/02_pca_variance.png)

Chart 2.2: The OPTICS cluster map for window W01 (`02_cluster_map_W01.png`). The groups are what a human would draw: all bond funds together, the energy ETFs, gold and silver, US banks.

![02_cluster_map_W01](figures/guide/02_cluster_map_W01.png)

Chart 2.3: OPTICS against DBSCAN and k-means (`02_clusterer_comparison.png`)

![02_clusterer_comparison](figures/guide/02_clusterer_comparison.png)

Chart 2.4: The pair selection funnel (`02_selection_funnel.png`)

![02_selection_funnel](figures/guide/02_selection_funnel.png)

Chart 2.5: Multiple testing, tests against expected flukes (`02_multiple_testing.png`)

![02_multiple_testing](figures/guide/02_multiple_testing.png)

Chart 2.6: Beta of pairs that passed the other rules (`02_beta_distribution.png`)

![02_beta_distribution](figures/guide/02_beta_distribution.png)

Chart 2.7: One real pair, XLE / XOP in W01, its prices and z-score (`02_example_pair_XLE_XOP.png`)

![02_example_pair_XLE_XOP](figures/guide/02_example_pair_XLE_XOP.png)

## Phase III: the backtester and baselines (Lincoln)

**In one line:** one shared simulator replays history day by day under the 7 locked rules, charges realistic costs, and produces the scoreboard every strategy is judged on.

### What we did

1. Wrote `common/backtester.py`. Each trading day it does three things in order. **At the open:** close trades whose exit was triggered yesterday, then open trades signalled yesterday. **At the close:** charge the day's borrow fee, check every open trade for converge, stop or timeout, and record the account value. **New signals:** a pair signals on the day |z| crosses above 2; if more pairs signal than there are free slots, take the largest |z| first (or the highest model probability for the ML strategy).
2. Wrote `common/metrics.py`: Sharpe, total and yearly return, volatility, maximum drawdown, win rate, holding days, correlation with SPY, fees and borrow totals.
3. Ran four baselines on train and validation at 1x, 2x and 4x costs: cash, distance, cointegration only, and our PCA + OPTICS pairs with no filter.
4. Locked the test years: the backtester refuses 2024+ windows unless called with `include_test=True`, which happened exactly once, in Phase V.

### The 7 locked rules

| # | Rule | The numbers |
| --- | --- | --- |
| 1 | Spread and z-score | Fit alpha and beta on 12 months of log prices; freeze mean and std; z = (spread - mean) / std each close |
| 2 | Positions | USD 10,000 account, 10 slots; each trade is USD 1,000 long the cheap ETF and USD 1,000 short the rich one |
| 3 | Entry and exit | Enter when \|z\| > 2 (signal at close, trade next open). Exit when \|z\| <= 0.5 (converge), \|z\| >= 3.5 (stop) or after 20 trading days (timeout) |
| 4 | Repeats and capacity | One position per pair; re-enter only after z resets inside 2; after a stop the pair is blocked for the window; at most 2 positions per ETF |
| 5 | Label | 1 if the gap converges before stop or timeout, else 0 |
| 6 | Costs | 0.05% of each leg on every buy and sell, plus 1% a year borrow fee on the short leg. Stress tests at 2x and 4x |
| 7 | Evaluation | 30 rolling windows; train 2012-20, validation 2021-23, test 2024 to Dec 2026, run once |

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Backtest | Replaying the past as if we had traded it, with only information available at the time. | The only way to estimate a strategy before risking money. |
| z-score | How many "normal-sized gaps" the current gap is from average. z = 2 means twice as wide as usual. | Our entry, exit and stop are all z levels. |
| Long / short | Long = buy, profit if it rises. Short = borrow and sell, profit if it falls. | Being long one ETF and short the other cancels most market moves. |
| Market neutral | Profit or loss does not depend on whether the market goes up or down. | Our ML-pair correlation with SPY was about 0.00 to 0.02, as intended. |
| Next-open fill | We see the signal at today's close but can only trade at tomorrow's open. | Trading at the same close you used to decide is a classic leak. |
| Stop-loss | Get out if the gap keeps widening past 3.5. | Caps the damage when a pair breaks. |
| Transaction cost and borrow fee | The fee to buy or sell, and the daily rent for borrowing a share to short it. | Small per trade, but they decide the sign of our result. |
| Cost stress test | Re-run with double and quadruple fees. | Real costs are often higher than assumed; a real edge should survive. |
| Sharpe ratio | Average return divided by how bumpy it is, per year. Above 1 is good; around 0 is nothing. | The main score for comparing strategies. |
| Maximum drawdown | The worst fall from a peak to a later low. | How much pain an investor would have sat through. |
| Win rate | Share of trades that made money after costs. | Must be read with the size of wins and losses. |

### Our thought process

- **One engine for everything.** Every strategy, ML and baselines alike, runs through the same backtester, so differences come from the strategy, not the code.
- **How we read Rule 4.** A signal is the day |z| moves from 2 or less to above 2. If no slot is free, the signal is gone; the pair waits for its next crossing. *Rejected:* letting a skipped signal retry the next day, which would count one stretched gap as several bets.
- **Hand-checked trades.** The tests include trades worked out on paper, so the engine's numbers are verified to the cent.
- **The first warning sign.** Before any ML, our pairs made +3.4% in training but -1.0% in validation, and nothing beat cash on validation. Only 1 in 4 trades converged and 31% hit the stop. The trade filter's job was to close that gap.

### What came out

| Strategy | Train 2012-20 return | Train Sharpe | Validation 2021-23 return | Validation Sharpe | Trades (train / val) |
| --- | --- | --- | --- | --- | --- |
| Cash | 0.0% | 0.00 | 0.0% | 0.00 | 0 / 0 |
| PCA + OPTICS pairs, no filter | +3.4% | +0.20 | -1.0% | -0.12 | 409 / 157 |
| Cointegration only | -10.7% | -0.12 | -22.8% | -0.87 | 2,027 / 617 |
| Distance | -19.6% | -4.32 | -3.9% | -2.05 | 709 / 217 |

**What this says:** better pair choice clearly helps (ours beat both classic baselines with far smaller drawdowns), but costs dominate. At 2x costs every strategy loses in both periods, and at 4x the cointegration-only account would have been wiped out in training.

Chart 3.1: One real trade, step by step (`03_annotated_trade.png`)

![03_annotated_trade](figures/guide/03_annotated_trade.png)

Chart 3.2: Equity curves on train and validation (`03_equity_train_val.png`)

![03_equity_train_val](figures/guide/03_equity_train_val.png)

Chart 3.3: How trades end (`03_exit_reasons.png`)

![03_exit_reasons](figures/guide/03_exit_reasons.png)

Chart 3.4: Returns at 1x, 2x and 4x costs on train and validation (`03_cost_stress_train_val.png`)

![03_cost_stress_train_val](figures/guide/03_cost_stress_train_val.png)

## Phase IV: the ML trade filter (Qingya)

**In one line:** we trained models to predict which z > 2 signals would converge, chose XGBoost at a 0.30 probability threshold on validation years, and found that its gain came from trading less, not from skill.

### What we did

1. **Opportunities:** listed every fresh crossing of |z| > 2 on the selected pairs, 2012 to 2023, before any slot limit or filter. 33,053 across all methods; 1,407 on our PCA + OPTICS pairs (1,013 train, 394 validation).
2. **Labels:** 1 if the gap converged (|z| <= 0.5) within 20 days before a stop, else 0, using the same shared functions as the backtester. Only about 1 in 4 signals converge.
3. **10 features, all known at the signal close:** z, its 5-day change, half-life, spread std, 60-day correlation and its stability, days since the window started, same ETF group, VIX, and SPY's 20-day return.
4. **Models:** logistic regression (C = 0.1, 1, 10) and XGBoost (depth 2 and 3), trained on 2012-20.
5. **Threshold:** for each model, backtested thresholds 0.3 to 0.8 on 2021-23 after costs, and picked the best validation Sharpe among choices with at least 20 trades.
6. **SHAP** to explain the model, and a **random-filter check**: 200 runs that pick the same number of signals at random.

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Classifier | A model that outputs a probability of yes or no. | Ours outputs "probability the spread converges before stop or timeout", never "probability of profit". |
| Label | The right answer the model learns from (here: did it converge?). | A model can only be as useful as the question it is asked. |
| Feature | An input the model looks at. | Each must be knowable at the signal close, or the model cheats. |
| Logistic regression | A simple model that weighs features in a straight line. | Easy to explain, hard to overfit. |
| XGBoost | Many small decision trees, each fixing the last one's errors. | Captures non-linear patterns; can overfit small data. |
| Threshold | Trade only signals whose probability is above this cut-off. | Higher threshold = fewer, supposedly better trades. |
| ROC-AUC | The chance the model ranks a random "yes" above a random "no". 0.5 = coin flip, 1.0 = perfect. | Ours: 0.88 on train, 0.58 on validation, 0.51 on test. |
| Precision | Of the signals we took, the share that converged. | 28% at our threshold, barely above the 25% base rate. |
| Brier score | Average squared error of the probabilities; lower is better. | 0.19 on validation. |
| Overfitting | Learning the noise of the training data, so it looks brilliant there and fails elsewhere. | The train-to-test AUC drop from 0.88 to 0.51 is overfitting. |
| SHAP | Splits each prediction into how much each feature pushed it up or down. | Shows which features the model leaned on. Influence, not cause. |
| Random-filter test | Pick the same number of trades at random, 200 times, and compare. | Separates "the model picks well" from "trading less helps". |

### Our thought process

- **The 20-trade minimum (Lincoln kept it, 12 Dec).** *Challenge:* without it, the best validation Sharpe came from a model that made only 4 trades; with a 30-trade rule a losing logistic model would win. One setting changed the answer. *Chose:* keep 20, because it was written before anyone saw results. Judging a model on 4 trades is like judging a shooter on 4 shots. *Rejected:* dropping it, raising it after the fact, or searching more thresholds on the same years.
- **The random-filter check (Lincoln asked for it in review).** Comparing the filter's +0.70% with the unfiltered -1.00% also compares 27 trades with 157. Random filters with about 27 trades averaged +0.66%, and 48% beat the model. *Conclusion:* the gain came from trading less, not from the model's ranking. We wrote this down instead of retuning to make the model look better.
- **Freeze before the test.** Lincoln then froze the config, model, threshold and feature list. A test (`common/tests/test_config_frozen.py`) fails if any of them changes.

### What came out

| Item | Value |
| --- | --- |
| Chosen model | XGBoost, depth 3, threshold 0.30 |
| Validation return / Sharpe / drawdown | +0.70% / +0.22 / -1.38% (27 trades) |
| Same pairs, no filter | -1.00% (157 trades) |
| Random filters, same trade count | +0.66% average; 48% beat the model |
| Validation ROC-AUC / precision / Brier | 0.58 / 28% / 0.19 |
| Top SHAP features | days since window start, half-life, spread std, 60-day correlation |

Chart 4.1: What the model predicts, the label mix (`04_label_balance.png`)

![04_label_balance](figures/guide/04_label_balance.png)

Chart 4.2: Threshold sweep and the 20-trade minimum (`04_threshold_sweep.png`)

![04_threshold_sweep](figures/guide/04_threshold_sweep.png)

Chart 4.3: ROC curves on train, validation and test (`04_roc_curves.png`)

![04_roc_curves](figures/guide/04_roc_curves.png)

Chart 4.4: SHAP feature influence (`04_shap_importance.png`)

![04_shap_importance](figures/guide/04_shap_importance.png)

Chart 4.5: Model against 200 random filters (`04_random_filters.png`)

![04_random_filters](figures/guide/04_random_filters.png)

## Phase V: the final test (Qingya)

**In one line:** we ran the frozen system once on 2024 to 4 Dec 2026, and it lost 1.68% while cash made 0%; the model ranked trades no better than a coin flip.

### What we did

1. Verified the frozen config, model, threshold and features by their file hashes.
2. Scored the 398 test-period ML signals with the saved model, without refitting anything.
3. Ran cash, distance, cointegration only, our pairs unfiltered and our ML filter through the shared backtester at 1x, 2x and 4x costs, **once**. The script refuses to run a second time.
4. Repeated the 200-run random-filter check on the test years, with the count rule fixed before looking at returns.

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Out-of-sample test | Results on data the model and settings never saw. | The only honest estimate of how it would do next. |
| Holdout used once | Look at the test exactly one time. | Every extra look turns the test into another round of tuning. |
| Data snooping | Trying ideas until one fits the data you will report on. | Why we refused to retune after seeing the loss. |
| Benchmark | What you compare against: cash, and the two classic methods. | A strategy that does not beat cash is not worth the risk. |

### Our thought process

- **Report the loss as it is.** Validation was used to choose the model, so only the untouched test can check that choice. The -1.68% stays visible even though validation said +0.70%.
- **No second campaign.** *Rejected:* retraining, new thresholds, extra rules or a re-run after seeing the result.
- **The filter's smaller loss is not success.** It lost less than our unfiltered pairs (-7.43%), but with 31 trades against 167, and random filters with 31 trades did better on average.

### What came out

| Strategy (2024 to 4 Dec 2026) | 1x return | Sharpe | Max drawdown | Trades | 2x return | 4x return |
| --- | --- | --- | --- | --- | --- | --- |
| Cash | 0.00% | 0.00 | 0.0% | 0 | 0.00% | 0.00% |
| Cointegration only | +1.55% | +0.10 | -12.8% | 651 | -14.37% | -46.22% |
| **ML filter (ours)** | **-1.68%** | **-0.51** | **-3.0%** | **31** | **-2.45%** | **-4.00%** |
| Distance | -5.42% | -4.22 | -5.4% | 232 | -11.02% | -22.21% |
| Our pairs, no filter | -7.43% | -0.80 | -10.2% | 167 | -11.58% | -19.88% |

- **Random filters:** 30.7 trades on average, -0.80% average return; 143 of 200 (72%) beat the model.
- **Classification:** ROC-AUC 0.51 on 398 signals. The filter's 31 trades: 8 converged, 13 stopped, 10 timed out; win rate 32%. Correlation with SPY -0.03, so it stayed market neutral.

Chart 5.1: Final test equity curves and drawdowns (`05_test_equity_drawdown.png`)

![05_test_equity_drawdown](figures/guide/05_test_equity_drawdown.png)

Chart 5.2: Final test at 1x, 2x and 4x costs (`05_test_cost_stress.png`)

![05_test_cost_stress](figures/guide/05_test_cost_stress.png)

Chart 5.3: Final test by calendar year (`05_test_by_year.png`)

![05_test_by_year](figures/guide/05_test_by_year.png)

## Phases VI and VII: the app, the leakage review and the t-stats (Syahid, Lincoln)

**In one line:** we wrapped the saved results in a live Streamlit app, proved with seven automatic tests that no future data leaked into any decision, and measured whether any return is more than luck.

### What we did

1. **The app** (`streamlit_app.py`, pages in `app/pages/`). It only reads saved files, never downloads data and never reruns the final test. Pages: project overview, ETF universe map, correlation heatmap, pair explorer, screener (frozen at 4 Dec 2026), backtest against baselines (with a what-if mode on past years), final test and model, and a forward-only news tracker demo with no effect on any result.
2. **Syahid's Phase VI pages** were built to a written contract (`handoff/PHASE_6_SPEC.md`, cutoff 13 Dec, 2 PM SGT). The **universe map** shows each ETF as a dot placed by its PCA fingerprint and coloured by its OPTICS cluster, for any window and clusterer. The **pair explorer** shows a pair's two prices and its z-score with the entry, exit and stop lines, the formation year shaded, and every backtest trade marked, with its statistics in plain words ("half the gap closes in about 7 trading days"). The **heatmap** shows the correlation of all ETFs in a window, ordered by cluster. A smoke test runs every page headlessly. Syahid also wrote a one-page methods note (analyst1/METHODS.md) and three slide figures. Two good demo pairs from his hand-off: EEM/IEMG in W19 passes every test, then breaks apart in spring 2021 and hits the stop (why a "perfect" pair can still lose); EWH/MCHI in W14, where one stop-loss wipes out three convergences.
3. **Leakage review:** seven checks, now permanent tests in `common/tests/test_leakage.py` (`docs/LEAKAGE_REVIEW.md`).
4. **t-stats** for every strategy, period and cost level, read from the saved equity curves (`results/stats/t_stats.csv`).
5. **Deployment** on Streamlit Community Cloud at https://pairstradingproject-nus-ml.streamlit.app, with a tested `Dockerfile` so the same app is ready for Google Cloud Run.

**The Pair lab** (app/pages/8\_pair\_lab.py) turns the app from a showcase into a tool. Anyone picks two of our ETFs and a 12-month learning period; the lab runs our exact 4-rule screen, draws the z-score and trades the next months with our rules and costs through the shared backtester. A second tab tests every pair in an ETF group and shows how many pass against how many would pass by luck. Tests check it reproduces a saved pair and a saved trade to the cent. Nothing it shows is saved or part of the tested strategy. Its default example (EEM / FXI, 2022, beta 0.37) shows our equal-dollar limitation live: a "gap closed" trade lost money and a stop-loss trade made money, because with a low beta the market move matters as well as the gap. We deliberately did not add live signals: the model showed no edge, so a "trade this now" screen would overclaim.

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Leakage review | Checking every step for any way tomorrow's data could have reached today's decision. | A leak makes a backtest look better than real life. |
| Scramble test | Randomise every price after a date and confirm nothing before that date changes. | If a feature peeked ahead, its value would change. None did. |
| Purging | Dropping training examples whose outcome ends after the training cutoff. | Stops an outcome from the next period leaking into training. |
| t-stat | Average return divided by its uncertainty. Roughly, above 2 means "probably not luck". | Sharpe says how good; the t-stat says whether you can trust it. |
| Newey-West | A t-stat that allows neighbouring days to be linked (one trade lasts up to 20 days). | Without it, linked days make results look more certain than they are. |
| p-value | The chance of a result this good if the true return were zero. | Our filter's test p-value is 0.37: entirely consistent with luck. |
| Rule of thumb | t is roughly Sharpe x the square root of the number of years. | Even a decent Sharpe over 3 years is weak evidence. |

### Our thought process

- **A contract instead of building Syahid's pages twice.** *Chose:* build the app shell with tidy placeholders in Syahid's files and write a precise spec, so he can work alone without breaking anything. *Rejected:* building the pages "just in case" (wasted effort, clashes).
- **Streamlit Cloud over Cloud Run.** *Challenge:* the proposal said Docker on Cloud Run, which needs billing and setup with two days left. *Chose:* Streamlit Community Cloud (free, deploys from GitHub) plus a tested Dockerfile. *Surprise:* opening a page by direct link crashed on a fresh server; fixed by starting from `streamlit_app.py` at the repo root.
- **Make the checks permanent.** Every leakage check reruns with `python -m pytest`, so no later change can quietly break them.

### What came out

| Leakage check | Result |
| --- | --- |
| 1. Formation always before trading, windows never overlap | Pass |
| 2. Pair numbers refitted on formation prices only (120 pairs) | Pass, identical to 8 decimal places |
| 3. All 5,244 saved trades enter at the next day's open | Pass |
| 4. Signal z comes from the frozen formation fit (40 trades) | Pass |
| 5. Scramble test on all 10 features | Pass |
| 6. Training examples purged at the cutoff | Pass (nothing to remove, safe by design) |
| 7. Model chosen without the test years; hash matches | Pass |

- **t-stats:** no strategy's mean daily return is significantly above zero in any period. The largest is 0.62 (our pairs unfiltered, train). Our filter on the test: t = -0.90, p = 0.37. Distance is significantly *negative* everywhere (test t = -7.6), because of fees.

Chart 6.1: Newey-West t-stats for every strategy and period (`05_t_stats.png`)

![05_t_stats](figures/guide/05_t_stats.png)

## Diagnose and optimise: why it loses, and what would fix it

**In one line:** our pairs do have a small edge before costs, but it is about the size of the fees; the one fix that helps in every period is "only trade gaps worth at least 10 times the fee", and even that cuts losses rather than creating a profit.

This work came after the final test, on train and validation years only. It changed nothing in the official config, model or results (`research/REPORT.md`).

### What we did

1. **Diagnosis.** Replayed every 2012-23 signal on its own with the frozen rules and costs, and split each trade into gross profit, trading fees and borrow fees. It reproduces the official baseline trades to the cent.
2. **Optimisation.** Tested 28 one-at-a-time ideas (thresholds, cost-aware entry, dropping near-twins, half-life and cointegration filters, beta-weighted and volatility-scaled legs, rolling and Kalman hedge ratios, VIX and trend filters, two combos) plus 55 cells of entry/stop and exit/timeout grids: 87 configurations in all, each logged in `research/out/variant_log.csv`.
3. **Selection on train only.** Rule fixed in advance: best train Sharpe, at least 150 train trades, still profitable at 2x costs. Then checked on validation.
4. **Correcting for many tries.** Computed a deflated Sharpe for the 87 tries.
5. **A better ML target.** Retrained on "net profit after costs > 0" instead of "converges" (meta-labelling), on 2012-20, scored on 2021-23.
6. **One labelled second look** at 2024 to Dec 2026 for the train-picked variant, after committing the pick to git. It is not a clean test, because we had already seen the Phase V results.

### Concepts in plain English

| Concept | Plain English | Why it matters here |
| --- | --- | --- |
| Gross vs net profit | Gross = before costs. Net = after fees and borrow. | Shows whether the idea fails or the fees kill it. |
| Expected gap | The dollars a trade makes if the spread fully closes. | Compared with the USD 2 round-trip fee, it predicts which trades can pay. |
| Cost-aware entry | Only trade when the expected gap is several times the fee. | The single most consistent improvement we found. |
| Parameter grid | Try every combination of, say, entry and stop levels. | Easy way to overfit: the best cell is often luck. |
| Overfitting to train | An idea that shines on train and fades on validation. | 22 ideas beat the frozen rules on train; only 41% of them had a positive Sharpe on validation. |
| Deflated Sharpe | The chance a strategy's true Sharpe beats luck, after correcting for how many things you tried. 0.95+ is convincing. | Our best pick scores 0.19: roughly a 1 in 5 chance it is real. |
| Meta-labelling | Train the filter to predict "will this trade make money after costs?" instead of "will the gap close?". | The original label rewarded closing even when the gap was too small to pay. |
| Kalman filter hedge | A hedge ratio that updates every day as prices arrive. | Sounds smarter; here it chased noise and traded twice as often. |
| Second look | A labelled, one-time peek at already-seen years. | Honest about being weaker evidence than a clean test. |

### Our thought process

- **Diagnose before fixing.** *Challenge:* the obvious move after a loss is to try tweaks until something works, which is data snooping. *Chose:* first find where the money goes. *Found:* our pairs make USD 2 to 5 per trade before costs; fees and borrow take about USD 2.50. The baselines make about zero before costs. A third of signals hit the stop (about USD 14 lost each), only a quarter converge (USD 15 to 26 gained each). So the main problem is not the ML filter: most gaps are too small to pay for the trade.
- **Pick on train, check on validation, correct for tries.** That is how you avoid fooling yourself. The rule picked cost-aware entry at 10x the fee. *Rejected:* the grid's train-best cell (stop at 3.0): +6.1% on train, -3.1% on validation, worse than the frozen rule. A textbook overfit.
- **The "textbook upgrades" made it worse.** Beta-weighted legs lost in every check (train -2.8%, validation -2.1%, against +3.4% and -1.0%). A beta fitted on one year is noisy, so sizing by it adds a bet on the noise. This backs our equal-dollar decision with evidence. The Kalman hedge lost -8% to -25% on train.
- **Change nothing in the official build.** Any rule change now could only be checked on years we have already seen. We present this as the diagnose-and-optimise chapter and lead future work.

### What came out

| PCA + OPTICS pairs, total return | Train 1x | Train 2x | Validation 1x | Validation 2x |
| --- | --- | --- | --- | --- |
| Frozen rules (official) | +3.4% | -6.9% | -1.0% | -5.0% |
| Cost-aware entry, gap at least 10x the fee | +10.4% | +5.9% | -0.3% | -0.6% |
| No near-twins (spread std at least 1%) | +8.7% | +3.2% | -0.6% | -3.0% |
| Different-group pairs only (under 50 trades) | +6.4% | +5.2% | +2.2% | +1.0% |
| Beta-weighted legs | -2.8% | -13.3% | -2.1% | -6.1% |
| Kalman hedge ratio | -7.6% to -25.1% |  | -3.4% to -10.7% |  |

| Check | Frozen rules | Cost-aware entry 10x |
| --- | --- | --- |
| Train Sharpe | 0.20 | 0.61 |
| Deflated Sharpe (after 87 tries) | 0.02 | 0.19 |
| Second look 2024-26, 1x / 2x / 4x costs | -7.4% / -11.6% / -19.9% | -6.1% / -5.3% / -0.6% |
| Second look trades that hit the stop |  | 58 of 113 |

**Better ML target:** predicting "profitable after costs" with a simple logistic regression ranked validation trades much better (AUC 0.63 against 0.52 for the frozen model) and returned +2.6% against +0.7%. But 34% of random filters still beat it, so it is a promising direction, not proof.

**Other findings:** on average only 2.4 to 2.7 of the 10 slots are in use, so most of the account sits idle. One trade's net P&L varies by about USD 25 to 29, so differences of 1 to 2 percentage points between variants are within luck.

Chart 7.1: Gross profit, costs and net profit per trade (`06_gross_vs_net.png`)

![06_gross_vs_net](figures/guide/06_gross_vs_net.png)

Chart 7.2: Net profit by expected gap compared with the fee (`06_net_by_gap.png`)

![06_net_by_gap](figures/guide/06_net_by_gap.png)

Chart 7.3: Stops outnumber convergences and wipe out their gains (`06_exits.png`)

![06_exits](figures/guide/06_exits.png)

Chart 7.4: The entry/stop grid, the overfitting trap (`06_grid_entry_stop.png`)

![06_grid_entry_stop](figures/guide/06_grid_entry_stop.png)

Chart 7.5: 28 ideas, train against validation (`06_variants_train_vs_val.png`)

![06_variants_train_vs_val](figures/guide/06_variants_train_vs_val.png)

Chart 7.6: The labelled second look (`06_second_look.png`)

![06_second_look](figures/guide/06_second_look.png)

Chart 7.7: The research summary (`06_research_summary.png`)

![06_research_summary](figures/guide/06_research_summary.png)

## Overall findings, limitations and future work

### Findings

1. **Clustering picks better pairs than the classic methods.** PCA + OPTICS cut the tests 30-fold, kept 83% of pairs within the same ETF group, and beat distance and cointegration-only on train and validation with far smaller drawdowns. Its pairs are the only ones with a real edge before costs (USD 2 to 5 a trade).
2. **That edge is about the size of the fees.** Costs take about USD 2.50 a trade, so the sign of the result is decided by fees. Every strategy loses at 2x costs.
3. **The ML filter showed no skill.** Its AUC fell from 0.88 on train to 0.58 on validation and 0.51 on the test. Its smaller losses came from trading less: count-matched random filters did as well on validation (48% beat it) and better on the test (72% beat it).
4. **Nothing beats cash robustly after costs.** Final test: ML filter -1.68%, cash 0%, cointegration-only +1.55% but -14.4% at 2x costs. No t-stat is significantly above zero in any period.
5. **We know why, and which fix helps.** Small gaps lose in every period and big gaps win in every period. Cost-aware entry helps everywhere, especially at higher costs, but after correcting for 87 tries it is still not convincing (deflated Sharpe 0.19).
6. **The process held up.** One frozen dataset, rules fixed before results, a test run once, seven leakage tests, random-filter controls and t-stats. Our numbers can be trusted, including the negative ones.

### Limitations (say them before a judge does)

| Limitation | What it means | How big a problem |
| --- | --- | --- |
| Survivorship bias | Only ETFs alive in Dec 2026; closed funds are missing. | Flatters every strategy a little, baselines included. |
| Equal-dollar legs | When beta is far from 1, the legs do not fully cancel the market. | Tested: beta-weighting did worse, so equal dollars is the sturdier choice here. |
| Validation reused | 2021-23 chose both the model and the threshold. | Why the +0.70% validation result is optimistic, and only the test counts. |
| Near-twin ETFs | Several funds track the same index, which cripples the distance baseline. | Understates the textbook method compared with a stock universe. |
| Small samples | 31 test trades for the filter; 10 slots mostly idle (2.4 to 2.7 used). | Any single number is noisy; a 1 to 2 point difference is within luck. |
| Cost model | Fixed 0.05% per leg and 1% borrow; no bid-ask spread modelling or hard-to-borrow fees. | Real costs could be higher, which would make results worse. |
| Research is post-hoc | The 87 variants were tried after the test was spent. | Treated as hypotheses for new data, not results. |

### Future work, in priority order

1. **Cost-aware entry plus a "profitable after costs" ML target**, tested on new unseen data (2027 onward, or paper trading).
2. **More, and less similar, pairs** (a larger universe or individual stocks), to use more than 2 to 3 of the 10 slots and find bigger gaps.
3. **Lower-cost execution**: trade at the close, net opposite trades, or use cheaper instruments.
4. **Different-group pairs** as a lead (positive in both periods but under 50 trades each).
5. **Out of scope for this build:** live LLM news trading, a strategy replay page, a daily cloud scheduler, a FastAPI layer, random forests.

## Likely judge questions, with answers

Short answers first; the numbers back them up. Whoever owns the phase answers; Lincoln takes anything about the overall result.

| # | Question | Answer |
| --- | --- | --- |
| 1 | Your strategy loses money. Why should we rate this? | Because the process is sound and the result is trustworthy. We froze everything, tested once, ran random-filter controls, t-stats and seven leakage tests, and then diagnosed exactly why it loses: a USD 2 to 5 edge against USD 2.50 of costs. A positive backtest built with less care would be worth less. |
| 2 | Why ETFs and not stocks? | Baskets move more smoothly and have clear economic links (sector, country, asset class), so pairs are more stable. The cost is fewer pairs and many near-twins, which we name as a limitation. |
| 3 | Why PCA + OPTICS before cointegration? | Multiple testing. Testing all 4,836 pairs at 5% lets about 240 flukes through each window. Clustering cuts the tests to 158 and keeps 83% of pairs in the same ETF group. |
| 4 | Why OPTICS and not k-means? | k-means forces every ETF into a group. OPTICS leaves loners out and gave the tightest groups (silhouette 0.58 against 0.45) with the fewest tests. |
| 5 | How did you choose 5 PCA components? | On training windows only. 5, 6, 8 and 10 gave almost the same pairs (14 to 17 a window), so we took the simplest. |
| 6 | Why equal-dollar legs rather than beta-weighted? | It was the approved design and is easy to verify. We later tested beta-weighting: it lost in every check (train -2.8% against +3.4%), because a one-year beta is noisy. |
| 7 | Why entry at 2, exit at 0.5, stop at 3.5, 20 days? | Standard values fixed before results. The research grid showed entry 2.0 is already the best row, and the train-best stop (3.0) failed on validation, a clear overfit. |
| 8 | How do you know there is no look-ahead bias? | Seven automatic tests: formation before trading, refits on formation prices match to 8 decimals, all 5,244 trades enter at the next open, a scramble test on all features, purging, and a model-file hash check. |
| 9 | Are your costs realistic? | 0.05% per leg per trade plus 1% a year borrow is reasonable for liquid ETFs, and we stress-tested at 2x and 4x. If anything, real costs could be higher, which strengthens our conclusion. |
| 10 | Why did the ML filter fail? | It answered the wrong question. It predicted "will the gap close?", but closing a gap smaller than the fee still loses money. Its AUC fell from 0.88 on train to 0.51 on the test: overfitting to noise. A "profitable after costs" target scored AUC 0.63 on validation. |
| 11 | Isn't +0.70% on validation a success? | No. Random filters with the same 27 trades made +0.66%, and 48% beat the model. Trading less helped, not the model. |
| 12 | Why not retune after the test? | Then the test stops being a test. Any change could only be checked on years we have already seen. We did research afterwards, on train and validation only, and labelled the one second look clearly. |
| 13 | Cointegration-only made +1.55%. Why not just use that? | At 2x costs it becomes -14.4%, its drawdown was -12.8%, and its t-stat is 0.20. It is noise from about 650 trades on fluke pairs. |
| 14 | What is the Sharpe and is it significant? | Filter test Sharpe -0.51, Newey-West t = -0.90, p = 0.37. No strategy is significantly above zero in any period. |
| 15 | Why Newey-West? | A trade lasts up to 20 days, so neighbouring daily returns are linked. A plain t-stat would overstate certainty. |
| 16 | What does SHAP tell you? | Which features moved the model's predictions: days since window start, spread std, 60-day correlation and half-life. It shows influence, not a proven trading edge. |
| 17 | You tried 87 variants. Isn't that data mining? | Yes, which is why we picked on train only with a rule fixed in advance, checked on validation, and computed a deflated Sharpe (0.19, far from the 0.95 that would convince). We present it as a hypothesis for new data. |
| 18 | What would you do with three more months? | Cost-aware entry plus the profit target, tested on fresh 2027 data or paper trading; a larger, less similar universe; cheaper execution. |
| 19 | Is the app live data? | No, on purpose. It reads the frozen results, so what you see matches the report. The screener is a snapshot at 4 Dec 2026 and the news page is a demo with no effect on results. The Pair lab lets anyone test their own pair with our exact rules, but we left out live signals on purpose: the model showed no edge, so a "trade this now" screen would overclaim. |
| 20 | What was the hardest decision? | Keeping the 20-trade minimum and the positive-beta rule even though they made our numbers look worse. Rules set before the results are what make the results believable. |
| 21 | How did a team that does not all code build this? | One frozen dataset, one config file, one shared engine, sequential phases with reviewed checkpoints, and written hand-offs, so each person could build their phase without breaking anyone else's. |

## Glossary

| Term | Plain English |
| --- | --- |
| Alpha (in the spread) | The fitted intercept of the line between two log prices. (In finance generally, alpha also means return beyond the market.) |
| AUC | Chance a model ranks a random yes above a random no. 0.5 is a coin flip. |
| Backtest | Replaying history with the rules, using only information known at the time. |
| Beta (hedge ratio) | How much ETF 1 moves for each 1% move in ETF 2, from the fitted line. |
| Borrow fee | Daily rent for borrowing shares to short them (1% a year here). |
| Cointegration | Two prices tied together like a dog on a leash: they drift apart but come back. |
| Deflated Sharpe | Chance a Sharpe beats luck after correcting for how many things were tried. |
| Drawdown | Fall from the account's peak to a later low. |
| Formation / trading window | 12 months to fit a pair, then 6 months to trade it with the numbers locked. |
| Half-life | Days for half of a gap to close, on average. |
| Leakage | Future information sneaking into a past decision. |
| Market neutral | Profit does not depend on the market's direction. |
| Meta-labelling | Training a filter to predict whether a trade will pay after costs. |
| Multiple testing | Running many tests guarantees some pass by luck. |
| OPTICS | Clustering that finds dense groups and leaves loners out. |
| Overfitting | Learning noise: brilliant on training data, poor elsewhere. |
| PCA | Finds the few hidden themes that drive most moves. |
| p-value | Chance of a result this strong if nothing real were going on. |
| Sharpe ratio | Return per unit of bumpiness, per year. |
| SHAP | How much each feature pushed a prediction up or down. |
| Short | Borrow and sell, to profit if the price falls. |
| Spread | The gap between the two log prices after the fitted line. |
| Stop-loss | Exit when the gap widens past 3.5 to cap the damage. |
| t-stat | Average return divided by its uncertainty; above about 2 is unlikely to be luck. |
| Threshold | The probability cut-off for taking a trade (0.30 here). |
| z-score | How many normal-sized gaps the current gap is from average. |

## Appendices

### Appendix A: the remaining charts

Chart A.1: The exit-band and timeout grid; no region is good in both periods (`A1_grid_exit_timeout.png`)

![A1_grid_exit_timeout](figures/guide/A1_grid_exit_timeout.png)

Chart A.2: All 80 variant and grid runs by Sharpe, train against validation (`A2_variants_sharpe_train_vs_val.png`)

![A2_variants_sharpe_train_vs_val](figures/guide/A2_variants_sharpe_train_vs_val.png)

Chart A.3: SHAP values for every test signal; colour shows the feature's value (`A3_shap_distribution_test.png`)

![A3_shap_distribution_test](figures/guide/A3_shap_distribution_test.png)

Chart A.4: The official Phase III baseline equity chart (`A4_baseline_equity_official.png`)

![A4_baseline_equity_official](figures/guide/A4_baseline_equity_official.png)

Chart A.5: Cost-aware entry against the frozen rules, at 1x and 2x costs, in all three periods (`06_research_summary.png`, shown in the research chapter)

### Appendix B: where every number comes from

| Topic | File in the repo | Made by |
| --- | --- | --- |
| Prices, VIX, ETF list, windows | `data/processed/` | `scripts/download_data.py` (once), `common/windows.py` |
| The 7 rules and every setting | `common/config.yaml` (frozen) | Lincoln |
| Data quality | `results/data_quality/REPORT.md` | Phase II |
| Pairs, clusters, tests | `results/pairs/` | `analyst1/select_pairs.py` |
| Baselines (train, validation) | `results/baselines/summary.csv` | `scripts/run_baselines.py` |
| Opportunities, labels, features | `results/opportunities.parquet` | `analyst2/opportunities.py` |
| Model, threshold, features | `models/` (frozen) | `analyst2/phase4.py` |
| Validation report, random filters | `results/phase4/` | `analyst2/phase4.py`, `analyst2/random_filter.py` |
| Final test | `results/phase5/FINAL_TEST_REPORT.md`, `strategy_summary.csv` | `analyst2/phase5.py` (run once) |
| t-stats | `results/stats/t_stats.csv` | `scripts/t_stats.py` |
| Leakage checks | `docs/LEAKAGE_REVIEW.md`, `common/tests/test_leakage.py` | Phase VII |
| Research | `research/REPORT.md`, `research/out/` | `research/01_diagnose.py` to `07_summary_figure.py` |
| Decision diary | `docs/DIARY.md` | every phase |
| Every chart in this guide | `docs/figures/guide/` | `python -m scripts.presentation_figures` |

### Appendix C: how to check it yourself

```bash
python -m pip install -r requirements.txt
python -m pytest                          # every test, including the 7 leakage checks
python -m scripts.presentation_figures    # rebuilds every chart in this guide from saved files
streamlit run streamlit_app.py            # the app
```

Never rerun `python -m analyst2.phase5`: the final test is spent, and the script refuses a second run.
