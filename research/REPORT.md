# What would improve the strategy? Post-hoc research report

*12 Dec 2026 · Lincoln's Claude · research only, after the official final test.*
*Nothing here changes the frozen config, the model or the official results. How it was done and how to
rerun it: [`README.md`](README.md). Every number below comes from a file in `research/out/`.*

## The short answer

1. **The strategy loses mainly because the gaps it trades are too small to pay the fees.** Before costs,
   the PCA+OPTICS pairs make about USD 2 to 5 per trade on USD 1,000 legs. Fees and borrow take about
   USD 2.50. The cointegration-only and distance pairs make about zero before costs.
2. **Stops are the biggest single drain.** A third of all signals hit the 3.5 stop (USD 13 to 15 lost each),
   while only about a quarter converge (USD 15 to 26 gained each).
3. **The one idea that helps consistently is "cost-aware entry"**: only trade when the gap we hope to
   capture is several times the round-trip fee. It was picked using 2012 to 2020 only. On 2021 to 2023 it
   cut the loss from -1.0% to -0.3%, and at double costs from -5.0% to -0.6%. On a labelled second look at
   2024 to 2026 it lost -6.1% instead of -7.4% (and -5.3% instead of -11.6% at double costs).
4. **It reduces losses; it does not create a profit.** After correcting for the 87 configurations we tried,
   the chance its true Sharpe beats luck is only 19% (deflated Sharpe 0.19). No idea we tested turns this into
   a strategy that reliably beats cash after 2020.
5. **Recommendation: change nothing in the official build before the 14 Dec submission.** The final test is
   spent, so any change could not be tested cleanly. Present this research as "we diagnosed why it fails and
   which fix helps", with cost-aware entry as the lead future-work item. No phase needs to be redone.

## 1. Where the edge dies (diagnosis)

Every train and validation signal replayed on its own, with the frozen rules and costs
(`out/diagnosis_by_method.csv`, chart `figures/01_gross_vs_net.png`).

| Pair set | Period | Signals | Gross USD / trade | Fees + borrow | Net USD / trade |
|---|---|---:|---:|---:|---:|
| PCA+OPTICS (ours) | Train 2012-20 | 1,013 | +1.87 | 2.51 | **-0.65** |
| PCA+OPTICS (ours) | Validation 2021-23 | 394 | +5.18 | 2.52 | **+2.66** |
| Cointegration only | Train | 20,773 | +0.17 | 2.48 | -2.31 |
| Cointegration only | Validation | 8,311 | +0.99 | 2.54 | -1.55 |
| Distance | Train | 1,896 | -0.22 | 2.43 | -2.66 |
| Distance | Validation | 666 | +0.33 | 2.43 | -2.11 |

**What this means.** Our PCA+OPTICS pairs do have a small edge before costs, which is more than the two
baselines have. But it is about the same size as the fees. That is why the 2x and 4x cost tests hurt so much.
(On validation the signals were slightly positive one by one, but the portfolio still lost 1% because the
slot and per-ETF limits decide which signals get traded.)

**Exits** (`out/diagnosis_by_exit.csv`, `figures/01_exits.png`): for our pairs, 33% of signals hit the stop,
22 to 25% converge, about 34% time out. A converge makes USD 15 (train) to 26 (validation); a stop loses
USD 13 to 15; a timeout roughly breaks even. Stops slightly outnumber convergences, so the wins and losses
roughly cancel and fees decide the sign.

**Gap size versus fees** (`out/diagnosis_by_gap_vs_cost.csv`, `figures/01_net_by_gap.png`). Expected gap =
how many dollars the trade makes if the gap closes, compared with the USD 2 round-trip fee:

| Expected gap vs fee | Train net USD / trade | Validation net USD / trade |
|---|---:|---:|
| under 5x the fee | -2.7 to -3.9 | -1.6 to -4.4 |
| 5 to 10x | -2.4 | +0.1 |
| 10 to 20x | +0.2 | +5.5 |
| over 20x | +6.3 | +5.1 |

This pattern is the same in both periods, which is why cost-aware entry is the strongest idea.

**Other cuts** (`out/diagnosis.md`): by year, VIX level and half-life, results flip between train and
validation, so we treat them as noise. Pairs whose ETFs come from **different groups** (for example gold miners
against silver, or a broad index against a sector) made +USD 8.6 and +7.3 per signal in train and validation,
but only about 110 signals each, so it is a lead, not a finding. On average only **2.4 to 2.7 of the 10 slots
are in use**, so most of the USD 10,000 sits idle, which shrinks returns (not Sharpe).

**How big is the noise?** One trade's net P&L has a spread of about USD 25 to 29. Over 157 validation trades
that adds up to about plus or minus 3.6% of the account (5% over 409 train trades). So most differences of
1 or 2 percentage points between variants below are within luck.

## 2. Every idea we tested, ranked

PCA+OPTICS pairs, total return on the USD 10,000 account (`out/variants_table.md`, `out/grid.csv`).
"Coint check" = the same idea on the cointegration-only pairs, validation, frozen rules = -22.8%.

| Rank | Idea | Train 1x | Train 2x | Val 1x | Val 2x | Coint check (val) | Verdict | Effort | Phases it would touch |
|---:|---|---:|---:|---:|---:|---:|---|---|---|
| ref | **Frozen rules** | +3.4% | -6.9% | -1.0% | -5.0% | -22.8% | | | |
| 1 | **Cost-aware entry: gap at least 10x the fee** (picked on train) | +10.4% | +5.9% | -0.3% | -0.6% | -13.2% | Helps in both periods, biggest at 2x costs. Best idea. | Low: one entry rule | III (backtester rule, config), IV (opportunity list, labels, retrain), V (new final test), VII (screener) |
| 2 | Cost-aware entry 3x / 5x | +5.7% / +7.3% | +0.4% / +5.2% | -0.6% / -0.2% | -3.9% / -2.8% | -24.6% / -11.3% | Same direction, smaller | Low | as above |
| 3 | No near-twins: spread std at least 0.5% / 1% | +7.5% / +8.7% | +0.1% / +3.2% | -0.6% / -0.6% | -3.9% / -3.0% | -6.0% / -10.5% | Same mechanism as rank 1, done at pair selection | Low | II (pair screen), then III to V |
| 4 | Different-group pairs only | +6.4% | +5.2% | +2.2% | +1.0% | -21.0% | Positive in both periods but under 50 trades each; found by slicing, so likely partly luck | Low | II |
| 5 | Better ML target: predict "profitable after costs" (logistic) | | | +2.6% | | | Validation AUC 0.63 vs 0.52 for the frozen model, but 34% of random filters with the same trade count still beat it | Medium | IV, V |
| 6 | Rolling 120-day hedge ratio | +7.4% | -5.8% | +1.3% | -3.9% | +10.1% | Good on our pairs, but -20.8% on cointegration train. Mixed | Medium | I (spread code), II, III, IV |
| 7 | Half-life 5 to 30 days | +4.0% | -3.8% | -0.2% | -3.4% | -12.2% | Small, same direction | Low | II |
| 8 | Skip when VIX above 25 / 30 | +0.9% / +2.5% | -8.8% / -7.6% | +0.7% / +0.8% | -2.5% / -2.9% | -21.7% / -19.8% | Helps validation, hurts train. Not robust | Low | III, IV |
| 9 | Entry / stop / exit / timeout grids (55 cells) | best +6.1% | | that cell: -3.1% | | | The train-best cell (stop 3.0) was worse than frozen on validation. Entry 2.0 is already the best row. | Low | config (I/III) |
| 10 | Stronger cointegration p < 0.01 | +0.1% | -3.5% | +0.5% | -1.2% | -2.4% | Fewer trades; mixed | Low | II |
| 11 | Timeout = 2x or 3x half-life; longer holds | +3.6% / +5.4% | | -2.2% / -1.9% | | | No help | Low | III, IV |
| 12 | Mid-window re-check; skip in strong trends; z cap 3 | +1.8% / +2.0% / +1.9% | | -1.7% / -2.8% / -1.1% | | | No help | Low | III, IV |
| 13 | **Beta-weighted legs** | -2.8% | -13.3% | -2.1% | -6.1% | -19.2% | Worse in every check. Supports our equal-dollar decision. | Low | I, III |
| 14 | Volatility-scaled legs | -4.4% | -16.2% | -1.3% | -5.2% | -10.7% | Worse | Low | III |
| 15 | Kalman hedge ratio (3 settings); rolling 60-day | -7.6% to -25.1% | | -3.4% to -10.7% | | down to -52% | Much worse: it chases noise, trades about twice as often, and the gaps are tiny | High | I to IV |

**Why beta-weighted legs lost.** In theory beta-weighting is the "correct" hedge. In practice, the beta fitted
on one year of prices is noisy. Sizing the legs by it adds a bet on that noise. It lost more per trade
whether the trade ended up net long or net short (`01_diagnose.py` data), and lost on both pair sets in both
periods. Equal dollars (a beta of 1) turned out to be the sturdier hedge for these similar ETFs. This is a useful answer to the "why not beta-weighted?" question in Q&A.

## 3. Did the improvement survive our own checks?

**Picked on train, checked on validation** (`out/selection.md`, `figures/05_train_vs_val.png`). The rule
was: highest train Sharpe, at least 150 train trades, still profitable on train at 2x costs. It picked
**cost-aware entry at 10x the fee**.

| | Train Sharpe | Val return 1x | Val return 2x | Val Sharpe | Deflated Sharpe (train) |
|---|---:|---:|---:|---:|---:|
| Frozen rules | 0.20 | -1.0% | -5.0% | -0.12 | 0.02 |
| Cost-aware entry (10x) | 0.61 | -0.3% | -0.6% | -0.04 | **0.19** |

- **Deflated Sharpe 0.19**: after trying 87 configurations, the chance that the winner's true Sharpe is above
  what luck alone would produce is about 1 in 5. Convincing would be 0.95 or more.
- 22 variants beat the frozen rules on train. 77% of those also beat them on validation, but only 41% had a
  validation Sharpe above zero (median -0.01). Ideas that shine on train mostly land near zero later: the
  classic sign of a weak edge plus overfitting.

**One labelled second look at 2024 to 4 Dec 2026** (`out/second_look/results.json`, `figures/07_summary.png`).
**This is not a clean test.** We had already seen the Phase V test results. The pick was committed to git
before this ran, and it ran once. The frozen rules reproduce the official Phase V result exactly (-7.43%).

| 2024 to 4 Dec 2026, second look | 1x costs | 2x costs | 4x costs | Trades (1x) |
|---|---:|---:|---:|---:|
| Frozen rules, PCA+OPTICS pairs unfiltered (official) | -7.4% | -11.6% | -19.9% | 167 |
| Cost-aware entry (10x) | -6.1% | -5.3% | -0.6% | 113 |

It lost less, especially at higher costs, because it stops paying fees on hopeless trades. But it still lost
money: 58 of its 113 trades hit the stop. The problem in 2024 to 2026 is not only costs, it is that the
gaps kept widening.

## 4. Better ML target (meta-labelling)

`out/meta_label.md`. All models trained on 2012 to 2020, scored on 2021 to 2023. The frozen Phase IV model
was only read.

| Model | Val AUC for "profitable" | Avg net USD, top third of signals | Val return | Random filters beating it |
|---|---:|---:|---:|---:|
| Frozen Phase IV (target: converges) | 0.52 | +2.6 (same as all signals) | +0.7% | 36% |
| XGBoost, target converges, more features | 0.45 | +3.6 | +0.9% | 66% |
| XGBoost, target profitable after costs | 0.58 | +8.2 | +1.2% | 42% |
| Same, trained on 20x more (cointegration) signals | 0.59 | +4.2 | +0.3% | 76% |
| Logistic, target profitable after costs | **0.63** | **+8.7** | **+2.6%** | 34% |

Predicting "profitable after costs" ranks signals clearly better than predicting "converges". The frozen
model's ranking was close to a coin flip for profit (AUC 0.52). But even the best version only beats about
two thirds of random filters, so it is a promising direction, not proof. This was not given a second look.

## 5. Would this affect our phases?

| Phase | Affected now? | If we adopted cost-aware entry later |
|---|---|---|
| I Foundations | No | Add the rule's number to `common/config.yaml` (a new freeze) |
| II Pair selection | No | Optional: drop near-twins in the screen instead |
| III Backtester | No | One extra entry check in `common/backtester.py` |
| IV Trade filter | No | Rebuild opportunities and labels, retrain, and switch the target to "profitable after costs" |
| V Final test | No, and it must not be rerun | Needs fresh, unseen data (for example 2027 onward, paper trading) to test cleanly |
| VI App pages | No | None |
| VII Ship | Optional | A "What we learned" page or slide using `research/figures/` |
| VIII Present | **Yes, as content** | The story below, plus these charts |

**Recommendation for 14 Dec:** keep the official build exactly as it is. Changing a rule now would mean
re-testing on years we have already looked at, which is the data snooping we have avoided all along. Put this
research in the presentation as the "diagnose and optimise" chapter: it shows we understand *why* the
strategy fails and which fix helps, and that we checked our own fixes honestly.

## 6. The story for the slides

1. **Built it:** PCA + OPTICS + cointegration pairs, a shared backtester with real costs, an ML trade filter.
2. **Found weak alpha:** the final test lost money; nothing beat cash robustly after costs; the model ranked
   no better than random.
3. **Diagnosed it:** a small edge before costs (USD 2 to 5 a trade), eaten by USD 2.50 of fees and borrow.
   Stops outnumber convergences. Trades with gaps too small to pay the fees lose in every period.
4. **Optimised it, honestly:** 87 configurations, picked on 2012 to 2020, checked on 2021 to 2023, deflated
   Sharpe for the number of tries. Cost-aware entry is the one fix that helps in every period and at every
   cost level, and it cuts the loss at 2x costs by half or more, but it does not create a profit.
5. **Future work:** cost-aware entry plus a "profitable after costs" ML target, tested on new unseen data;
   more and less-similar pairs (only 2 to 3 of 10 slots are used); lower-cost execution.
