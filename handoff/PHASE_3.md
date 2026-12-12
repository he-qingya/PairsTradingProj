# Phase III hand-off: Backtester, metrics and baseline results (Tech Lead brief, B1 Steps 3 and 4)

**Status:** built and tested, waiting for Lincoln's review and merge (checkpoint CP3).
**Next phase:** Phase IV (Qingya: opportunities, labels, trade filter) can start once Phases I to III are on main.

## What was built, in plain English

1. **The backtester** (`common/backtester.py`). A simulator that replays history day by day under the 7 rules and
   keeps a ledger of every trade, fee and dollar. Every strategy, ML and baselines alike, runs through this one engine,
   so comparisons are fair. Each day it does three things in order:
   - **At the open:** close trades whose exit was triggered at yesterday's close, then open trades signalled yesterday.
   - **At the close:** charge the day's borrow fee on short legs, check every open trade for converge (|z| at most 0.5),
     stop (|z| at least 3.5) or timeout (20 trading days since the signal), and record the account value.
   - **New signals:** a pair signals on the day |z| moves from 2 or less to above 2. If more pairs signal than there are
     free slots, it takes the largest |z| first (or the highest model probability for the ML strategy), never more than
     2 open trades per ETF.
   On a window's last day everything still open closes at that day's close. Windows run one after another in one account.
2. **The scoreboard** (`common/metrics.py`): Sharpe ratio, total and yearly return, volatility, maximum drawdown,
   win rate, number of trades, average holding days, correlation with SPY, and totals for fees and borrow costs.
3. **Baseline results** (`scripts/run_baselines.py`): cash, distance, cointegration-only, and the PCA + OPTICS pairs
   with no trade filter yet. Each runs on training and validation windows at 1x, 2x and 4x costs.
4. **A guard on the final test.** The backtester refuses to trade test windows (2024 to 2026) unless it is called with
   `include_test=True`. That call is for Qingya's single final run after Lincoln freezes the config (Rule 7).

**Updated 12 Dec 2026** after Lincoln's positive-beta rule. Only the cointegration-only and ML-pair validation rows
changed; the old numbers are kept in `docs/DIARY.md`.

## Results (USD 10,000 start, train = 2012 to 2020, validation = 2021 to 2023)

| Strategy | Split | Sharpe | Total return | Max drawdown | Trades | Win rate |
|---|---|---|---|---|---|---|
| Cash | both | 0.00 | 0.0% | 0.0% | 0 | n/a |
| Distance (top 20 SSD) | train | -4.32 | -19.6% | -19.7% | 709 | 13% |
| Distance (top 20 SSD) | val | -2.05 | -3.9% | -3.9% | 217 | 19% |
| Cointegration only | train | -0.12 | -10.7% | -30.1% | 2,027 | 44% |
| Cointegration only | val | -0.87 | -22.8% | -29.1% | 617 | 44% |
| PCA + OPTICS pairs, no filter | train | +0.20 | +3.4% | -6.3% | 409 | 45% |
| PCA + OPTICS pairs, no filter | val | -0.12 | -1.0% | -5.2% | 157 | 45% |

Chart: `results/baselines/equity_curves.png`. Full table with 2x and 4x costs: `results/baselines/summary.csv`.

**What this says, plainly:**
- **Clustering helps.** The PCA + OPTICS pairs beat both classic baselines on training and validation, with far smaller
  drawdowns. Cointegration-only trades lots of fluke pairs and swings wildly.
- **Nothing beats cash yet on validation after costs.** The ML pairs roughly break even (-1.0%). This is the gap the
  trade filter (Phase IV) has to close by skipping signals unlikely to converge. About 1 in 4 ML-pair trades converge;
  31% hit the stop.
- **Distance loses steadily** because its pairs are near-twins (SPY/IVV, AGG/BND) whose gaps are smaller than the fees.
- **Costs matter a lot.** At 2x costs every strategy loses on both splits. At 4x, cointegration-only would wipe out the
  account in training (flagged as `went_bust`).
- **Market-neutral:** correlation with SPY is near zero for the ML pairs (0.02 train, 0.00 val), as intended.

## How to check it worked

```bash
python -m pytest                     # expect: 37 passed
python -m scripts.run_baselines      # about 30 seconds; rewrites results/baselines/
```

Hand-checked trades (`common/tests/test_backtester.py`), each worked out on paper in the test:
1. A converge trade: short A at $102 and buy B, exit at $100.50, profit $14.71 before $1.99 of fees and $0.08 borrow.
2. A stop trade, after which the pair is blocked for the rest of the window (a later signal is ignored).
3. A trade still open on the window's last day, closed at that day's close.
Plus tests for the 20-day timeout, re-entry needing a fresh crossing, slot ranking by |z|, the 2-per-ETF cap,
the ML probability threshold, cost_mult, the cash baseline and the test-period guard. A real trade was also checked by
hand: KBE/XLF in Jan 2012, net +$20.63, matched to the cent.

## How to use it (Phase IV onward)

```python
from common.backtester import run_backtest, make_opp_id, signal_days, first_exit
trades, equity, metrics = run_backtest(pairs_df, close, open_, cfg,
                                       predictions=preds, threshold=0.6,   # ML strategy only
                                       cost_mult=1.0, splits=("val",))
```

- `pairs_df` is selected_pairs.csv filtered to one method.
- `predictions` has columns opp_id and prob. **Build opp_id with `make_opp_id(window_id, method, etf1, etf2, signal_date)`**,
  for example `W01_ml_XLE_XOP_20120305`, so the backtester can match each signal to its probability.
- For labels, use `signal_days()` to find the 2-sigma crossings and `first_exit()` for the outcome. A label is 1 when
  `first_exit` returns 'converge' (Rule 5). Using these keeps the labels and the backtester in exact agreement.

## Choices made while Lincoln was away (please confirm or change)

1. **What counts as a signal:** the day |z| crosses from 2 or less to above 2. A signal that misses out on a slot is
   gone, and the pair waits for its next crossing. This is how Rule 4's "come back inside 2 and cross out again" is coded.
2. **Timeout clock** starts at the signal day: the trade exits at the open after the 20th close following the signal,
   matching the label's "within 20 trading days".
3. **Borrow fee** is charged on each close the short leg is held, using that close's value.
4. **No interest on idle cash** (risk-free rate 0), so Sharpe is slightly flattering for cash-heavy strategies.
5. **Results per split start at USD 10,000 each**, so training and validation can be read on their own.
6. **Test windows are not run.** Their baseline numbers come in Phase V together with the final ML test.
7. **An extra "ML pairs, no filter" baseline** is included. It is also the ablation Qingya needs in Phase V.
8. **If the account goes below zero** (only cointegration-only at 4x costs), metrics flag `went_bust` and measure risk up to that day.

## Known issues and open questions

- The positive training result for ML pairs is small (+3.4% over 9 years) and is not significant on its own.
- Equal-dollar legs leave some market exposure when beta is far from 1 (agreed limitation).
- `common/config.yaml` is still not frozen. Lincoln freezes it after CP4.
