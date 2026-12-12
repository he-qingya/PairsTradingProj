# Leakage review (Phase VII, team plan B1 Step 4)

**Reviewed by:** Lincoln's Claude, 12 Dec 2026, after the final test (Phase V) was merged.
**Verdict:** no leakage found. Every check below passes, and each one is now an automatic test in
`common/tests/test_leakage.py`, so it reruns with every `python -m pytest`.

**What "leakage" means:** using information in a decision that you could not have had at that moment. In a
backtest, leakage makes results look better than real life. Each check below asks one question:
"could the future have sneaked into this step?"

| # | Question | How we checked | Result |
|---|---|---|---|
| 1 | Do we always learn on the past and trade the future? | For all 30 windows: the 12-month formation period ends before the 6-month trading period starts; trading periods never overlap; every train and validation window ends before 2024. | Pass |
| 2 | Are a pair's numbers (alpha, beta, mean, std) fitted on the formation year only? | Refitted 120 randomly chosen ML and cointegration pairs (all splits) on formation prices only and compared them with the saved values. Also confirmed the PCA/clustering code only slices formation prices. | Pass: identical to 8 decimal places |
| 3 | Do we act on a signal only the next morning? | For **all 5,244 saved trades** (14 backtest runs: train, validation and test): entry is the next trading day after the signal, at that day's open price; normal exits are at the next open after the exit signal; window-end exits at that day's close. | Pass: every trade |
| 4 | Is the z-score at the signal computed from the frozen formation fit? | Recomputed z on the signal day for 40 validation trades from the saved fit. Each matches and is past the ±2 entry line. | Pass |
| 5 | Do the model's inputs use only data up to the signal day? | **Scramble test:** rebuilt one training window's opportunities after randomly scrambling every price and VIX value after a cut-off date. All 10 features for signals on or before the cut-off came out exactly the same. If any feature had peeked ahead, they would have changed. | Pass |
| 6 | Were training examples whose outcome ends after the training cutoff dropped? | The model's 1,013 training examples equal the ML training opportunities with an exit on or before 31 Dec 2020. In fact none ended later: the last training window force-closes every trade on 31 Dec 2020, so the purge rule had nothing to remove. | Pass (safe by design) |
| 7 | Was the model chosen without looking at the test years? | Phase IV never built test opportunities; the threshold sweep only has validation results; the final test's manifest records the exact model file hash, which matches `models/trade_filter.joblib`; the test ran once. | Pass |

## Things that are not leakage, but are limitations to say out loud

- **Survivorship bias.** The 100 ETFs are funds that still exist in Dec 2026. Funds that closed (often the worst
  ones) are missing. This flatters every strategy a little, the baselines included.
- **Adjusted prices.** Prices are adjusted for dividends and splits using today's adjustment factors. That is
  standard practice and does not change returns, but the price levels shown are not the exact historical quotes.
- **Labels near the end of a window are cut short.** A signal in the last few days of a window gets label 0 if
  it hasn't converged by the window's last day, because the backtester closes everything then. This matches how
  we trade, so it is consistent, not a leak.
- **Some features use the same day's close** (z, VIX, SPY return). That is fine because we only trade at the
  **next** day's open (check 3).
- **The same 2021-2023 years** were used to choose both the model and the threshold. That is why the validation
  result (+0.70%) is optimistic, and why only the untouched test result (-1.68%) counts.

## How to rerun

```bash
python -m pytest common/tests/test_leakage.py -v
```
