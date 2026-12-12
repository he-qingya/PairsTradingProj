# START HERE: read this before you build anything

This file is for every teammate and for whichever AI assistant they use (Claude, ChatGPT or any other).
**Paste this whole file into your assistant first**, then the hand-off for your phase (table below).
If anything in your assistant's own ideas conflicts with this file, `common/config.yaml` or the team plan, they win.
Last updated: 12 Dec 2026, after Phase V was merged and the app shell and Phase VI spec were added (Phase VII).

## 1. The project in one paragraph

**ML-Assisted Statistical ETF Pairs Arbitrage** (NUS Fintech Society ML/AI capstone). We find pairs of US ETFs
whose prices normally move together (PCA + OPTICS clustering, then a cointegration test). When the gap between
a pair stretches unusually wide, we bet on it closing: buy the cheap one, short the expensive one. A machine-learning
**trade filter** (logistic regression and XGBoost) then decides which of those bets are worth taking. Everything runs
through one shared backtester with realistic costs. Team: **Lincoln** (Tech Lead), **Syahid** (Analyst 1),
**Qingya** (Analyst 2). Submission is due **14 Dec 2026**: the GitHub repo, a live app link, and slides.

## 2. Which phase are you on? Read these files next

| Phase | Owner | What gets built | Status | Read first |
|---|---|---|---|---|
| I. Foundations | Lincoln | ETF universe, frozen data, shared code | **Done, on main** | `handoff/PHASE_1.md` |
| II. Pair selection | Lincoln's Claude (for Syahid) | Data-quality report, PCA, clustering, pair screen, baselines | **Done, on main** | `handoff/PHASE_2.md` |
| III. Backtester | Lincoln | Backtester, scoreboard, baseline results | **Done, on main** | `handoff/PHASE_3.md` |
| IV. Trade filter | Qingya | Opportunities, labels, features, dataset audit, models, threshold | **Done, on main** | `handoff/PHASE_4.md` |
| V. Final test | Qingya | The one final test run, comparisons, cost stress tests, SHAP, real screener | **Done, on main. Never rerun it.** | `handoff/PHASE_5.md`, `results/phase5/FINAL_TEST_REPORT.md` |
| **VI. App pages** | **Syahid** | Universe map, pair explorer, heatmap if time allows, method figures | **Next: PR due 13 Dec, 2 PM SGT** | **`handoff/PHASE_6_SPEC.md`** (the contract), `handoff/PHASE_2.md` |
| **VII. Integrate and ship** | **Lincoln** | Leakage review, app, deployment, README, submission | **In progress (app shell on main; due 14 Dec)** | All hand-offs, `app/` |
| VIII. Learn and present | Everyone (built by Lincoln's Claude) | Learning guide, slide deck, presenter script, chart script | **Done, on main (12 Dec). Rehearse with the presenter script.** | `docs/LEARNING_GUIDE.md`, `docs/PRESENTER_SCRIPT.md`, `docs/slides/` |

Also skim `docs/DIARY.md`: it explains every decision so far and why.

## 3. Golden rules for everyone

1. **Never download data.** The data was downloaded once (yfinance, adjusted prices, 2011-01-03 to 2026-12-04,
   100 ETFs plus VIX) and frozen in `data/processed/`. Never call yfinance, in your code or in the app. Load it like this:
   ```python
   from common.data import load_close, load_open, load_vix, load_universe, load_windows
   from common.config import load_config
   ```
2. **Never re-implement the maths.** Use `common/spread.py` (fit_spread, pair_zscore, half_life, ...) and
   `common/backtester.py` (run_backtest, signal_days, first_exit, make_opp_id). Then your labels, the backtester
   and the app all agree to the cent.
3. **Every number comes from `common/config.yaml`.** Never type 2.0, 0.5, 3.5, 20 or a cost rate into your own code.
   Read it with `load_config()`. Only Lincoln changes that file.
4. **Never edit another person's folder.** `common/`, `data/`, `scripts/`, `requirements.txt`, `app/Home.py`, `app/lib/`
   and pages 0 and 4 to 8 in `app/pages/` are Lincoln's. `analyst1/` and `app/pages/1_universe_map.py`, `2_heatmap.py`, `3_pair_explorer.py` are Syahid's.
   `analyst2/` and `models/` are Qingya's. Need a change elsewhere? Ask the owner.
5. **Never touch the test years until the final run.** Test windows (trading starting 2024 to 4 Dec 2026) are
   locked. The backtester refuses them unless called with `include_test=True`, and that call happens **once**,
   by Qingya in Phase V, after Lincoln freezes the config. Train and tune on train (2012 to 2020) and
   validation (2021 to 2023) only.
6. **Ask before adding a Python package.** Lincoln owns `requirements.txt`.

## 4. The 7 locked strategy rules (numbers live in `common/config.yaml`)

1. **Spread:** log prices. `spread = ln(P_etf1) - beta * ln(P_etf2) - alpha`, with alpha and beta fitted by OLS on the
   12-month formation window only. The mean and std are fixed from that window. `z = (spread - mean) / std` on each close.
2. **Positions:** USD 10,000 account, 10 slots of USD 1,000. Each trade is USD 1,000 long the cheap ETF and USD 1,000
   short the rich one (**equal dollars**). z > +2: short etf1, buy etf2. z < -2: the reverse.
3. **Entry and exit:** signal at day t's close, trade at day t+1's open. Exit at the next open after the first of:
   |z| <= 0.5 (converge), |z| >= 3.5 (stop), or 20 trading days (timeout). Anything open on the window's last day
   closes at that day's close.
4. **Repeats and capacity:** one open position per pair. Re-entry only after |z| comes back inside 2 and crosses out
   again. After a stop, the pair is blocked for the rest of the window. At most 2 open positions per ETF. With more
   signals than free slots, rank by model probability (ML) or |z| (baselines).
5. **Label:** 1 if |z| <= 0.5 is reached within 20 trading days before |z| >= 3.5, else 0. In the app it is called
   "probability the spread converges before stop or timeout", **never** "probability of profit".
6. **Costs:** 0.05% of each leg's value on every buy and sell, plus 1% a year borrow fee on the short leg (daily, /252).
   Stress tests at 2x and 4x costs.
7. **Evaluation:** 12-month formation, 6-month trading, rolling every 6 months (30 windows). Train 2012 to 2020,
   validation 2021 to 2023, test 2024 to 4 Dec 2026. A trade belongs to the period of its signal date. Drop training
   examples whose exit date falls after the training cutoff. The test runs **once**.

## 5. Decisions made since the team plan PDF was written

| Decision | What it means for you |
|---|---|
| **Equal-dollar legs, on purpose** | Sizing ignores beta. The imperfect hedge is presented as a limitation; beta-weighted sizing is future work. |
| **Pairs must have a positive beta** (12 Dec) | The pair screen now has four rules: cointegration p < 0.05, half-life 1 to 60 days, at least 12 mean crossings, **and beta > 0**. Opposite-moving pairs are a doubled market bet, not a hedge. Already applied to `results/pairs/selected_pairs.csv`. |
| **Distance baseline stays textbook** (12 Dec) | The top 20 pairs by smallest price gap, no screen. It loses because it picks near-twins (SPY/IVV) whose gaps are smaller than fees. Don't "fix" it; it's a limitation to present. |
| **Test years untouched** | See golden rule 5. |
| **Baselines so far** (validation, 1x costs) | Cash 0.0%, distance -3.9%, cointegration-only -22.8%, PCA + OPTICS pairs with no filter -1.0%. **The trade filter has to beat cash and the no-filter ML pairs.** |
| **Config frozen** (12 Dec, after CP4) | `common/config.yaml` and the Phase IV model (`models/trade_filter.joblib`, `threshold.json`, `features.json`) are locked. `common/tests/test_config_frozen.py` fails if any of them changes. Phase V uses them as they are: no retraining, no new threshold. |
| **Phase IV result** (validation, 1x costs) | XGBoost filter at threshold 0.30: +0.70%, Sharpe 0.215, 27 trades. But 200 random filters with the same trade count averaged +0.66%, and 48% beat the model. So the gain came from trading less, not model skill. Phase V repeats this random-filter check on the test years. Present it honestly. |
| **20-trade validation minimum kept** (12 Dec) | A model/threshold needed at least 20 validation trades to be chosen. It was set before results were seen; dropping it would have picked a 4-trade model. |
| **Final test result** (12 Dec, 2024 to 4 Dec 2026, 1x costs) | Cash 0%, cointegration-only +1.55% (but -14.4% at 2x costs), ML filter -1.68% (31 trades), random filters with the same trade count -0.80% on average (71.5% beat the model), ML pairs unfiltered -7.43%, distance -5.42%. The filter shows no model edge (test ROC-AUC 0.51), and nothing beats cash robustly after costs. Present this honestly. The test is spent: never rerun or retune. |
| **Leakage review passed** (12 Dec, Phase VII) | 7 checks (formation-only fits, next-open fills on all 5,244 saved trades, point-in-time features, purging, frozen model) are now tests in `common/tests/test_leakage.py`. See `docs/LEAKAGE_REVIEW.md`. |
| **t-stats** (12 Dec, Phase VII) | `results/stats/t_stats.csv` (from `python -m scripts.t_stats`, read-only over saved equity curves). No strategy's mean daily return is significantly above zero in any period (largest t = 0.62); distance is significantly negative. |
| **Post-hoc research** (12 Dec, `research/`) | After the final test, Lincoln's Claude diagnosed why the strategy loses and tested 87 configurations on train and validation only (`research/REPORT.md`). Main finding: the gaps are too small to pay the fees; "cost-aware entry" helps in every period but does not create a profit. It is **research only**: the config, model and official results are unchanged. Don't copy its rules into your phase. |

## 6. Key files and their exact columns

| File | Made by | Columns |
|---|---|---|
| `data/processed/close.parquet`, `open.parquet` | Lincoln (frozen) | Index = trading date, one column per ticker, adjusted prices |
| `data/processed/vix.parquet` | Lincoln (frozen) | date, vix_close |
| `data/processed/universe.csv` | Lincoln (frozen) | ticker, group (sector/country/bond/commodity/broad), inception_date |
| `data/processed/windows.csv` | Lincoln | window_id, formation_start, formation_end, trading_start, trading_end, split |
| `results/pairs/selected_pairs.csv` | Phase II | window_id, method (ml / distance / coint), etf1, etf2, alpha, beta, spread_mean, spread_std, half_life, coint_pvalue, n_crossings, cluster_id, same_group |
| `results/pairs/candidates_all.csv.gz` | Phase II | the same plus selected, reject_reason, ssd (open with `pd.read_csv`) |
| `results/opportunities.parquet` | **Qingya, Phase IV** | opp_id, window_id, method, etf1, etf2, signal_date, direction, the feature columns, label, exit_date, exit_reason |
| `models/trade_filter.joblib`, `threshold.json`, `features.json` | **Qingya, Phase IV** | fitted pipeline, chosen threshold, feature order |
| `results/predictions.parquet` | **Qingya** | opp_id, prob |
| `results/<experiment>/trades.parquet`, `equity.parquet`, `metrics.json` | the backtester | trades with costs, daily account value, the scoreboard |

**Phase IV tips** (details in `handoff/PHASE_3.md`):
- Build every `opp_id` with `make_opp_id(window_id, method, etf1, etf2, signal_date)`, for example `W01_ml_XLE_XOP_20120305`.
- Find signals with `signal_days()` and outcomes with `first_exit()`. Label = 1 when `first_exit` returns `converge`.
- Each feature may only use data up to the signal date.
- Choose the threshold by **validation Sharpe after costs**, using
  `run_backtest(pairs_df, close, open_, cfg, predictions=preds, threshold=t, splits=("val",))`.

## 7. Keep the decision diary

Whenever you try something, choose between options, reject an idea or get a surprise, **append** a dated entry to
the bottom of `docs/DIARY.md` in plain English (it becomes the slides and the learning guide). Never rewrite an older
entry; add a new one that corrects it.

```
## <date> · Phase <N> · <your name>: <one-line title>
**Tried:** ...
**Chose:** ...
**Why:** ...
**Rejected:** ...
**Surprise:** ... (with a chart saved under docs/figures/ if there is one)
```

## 8. How to set up, check and submit your work

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pytest                   # run from the repo root; everything should pass before you start
streamlit run streamlit_app.py     # the web app (reads saved files only)
```

1. **Work on your own branch**, never on `main`. Qingya: `analyst2-data-audit` (merge `main` into it first to get
   Phases I to III). Syahid: `analyst1-app-pages` (new, from the latest `main`).
2. **Write tests** for your own code and keep `python -m pytest` passing.
3. **Write `handoff/PHASE_N.md`** in plain English, using the same headings as `handoff/PHASE_3.md`: what was built,
   results, how to check it worked, how the next person uses it, choices made and open questions.
4. **Add your diary entries** to `docs/DIARY.md`.
5. **Open a pull request into `main`** and tell Lincoln. He reviews it and merges it. That is the checkpoint, and the
   next phase starts from `main`.
