# Phase II hand-off: Pair selection (Analyst 1 brief, B2 Steps 1 to 6)

**Status:** built and tested, waiting for Lincoln's review and merge (checkpoint CP2).
**Built by:** Lincoln's Claude, on Lincoln's instruction (Syahid takes Phase VI, the app pages).
**Next phase:** Phase III (backtester) is built on top of this, on the same branch.

## What was built, in plain English

1. **Data-quality report** (`results/data_quality/REPORT.md`). The frozen data has no gaps and no bad prices.
   Six ETFs started after Jan 2011 and sit out the early windows (XLC misses the first 15). Every window keeps
   at least 94 of the 100 ETFs. 65 one-day moves above 15% are listed; the largest are the March 2020 oil crash.
2. **PCA fingerprints.** For each of the 30 formation windows, keep the ETFs with a full year of prices, turn
   prices into daily returns, standardise them and run PCA with 5 components. Those 5 "themes" explain
   68% to 85% of all daily movement (77% on average). Each ETF's 5 loadings are its fingerprint.
3. **OPTICS clustering** groups ETFs with similar fingerprints. In the first window it found, for example:
   all the bond funds; the energy ETFs (XLE, XOP, OIH, VDE); gold and silver (GLD, IAU, SLV, GDX, GDXJ, PPLT);
   US banks (XLF, VFH, KBE, KIE); emerging markets. About a third of ETFs fit no group ("noise") and are not paired.
4. **The screen** (B2 Step 4). Inside each cluster, a pair is kept only if Engle-Granger p < 0.05, half-life is
   1 to 60 days, the spread crossed its mean at least 12 times, and beta is positive (the two ETFs move the same
   way; added on Lincoln's decision of 12 Dec 2026, see below). All maths comes from `common/spread.py`.
5. **Two baselines.** *Distance*: the 20 pairs whose rescaled price lines stayed closest (smallest SSD).
   *Cointegration-only*: every possible pair, same screen, no clustering.

## Results

| Method | Pairs tested per window | Pairs kept per window | Share of kept pairs in the same ETF group |
|---|---|---|---|
| ml (PCA + OPTICS + screen) | 158 | 15 | 83% |
| coint (screen on all pairs) | 4,836 | 318 | 27% |
| distance (top 20 SSD) | 4,836 ranked, 0 tests | 20 | 99% |

Across all 30 windows: 453 ml pairs, 9,544 coint pairs, 600 distance pairs (461 and 11,857 before the positive-beta rule).

**Multiple testing (the key slide).** Cointegration-only runs about 4,800 tests a window. At a 5% bar, about 240
pairs would pass by luck alone, so many of its pairs are flukes such as TLH (long bonds) against XOP (oil drillers),
which the positive-beta rule now removes.
Clustering first cuts the tests to about 160 and keeps mostly sensible pairs (83% from the same ETF group).

**Clustering comparison** (average over 30 windows):

| Clusterer | Clusters | ETFs left unpaired | Candidate pairs | Pass the screen | Pass rate | Silhouette (higher = tighter groups) |
|---|---|---|---|---|---|---|
| OPTICS (main) | 13.7 | 32.9 | 158 | 15.1 | 9.2% | 0.58 |
| DBSCAN | 8.8 | 27.6 | 542 | 51.1 | 9.8% | 0.56 |
| k-means (k = 10) | 10.0 | 0 | 641 | 56.5 | 9.0% | 0.45 |

OPTICS gives the tightest groups and the fewest tests. Pass rates are similar for all three, which is an honest
finding: clustering mainly removes nonsense candidates rather than raising the pass rate.

**Settings check (training windows only, so nothing is tuned on validation or test):** 5, 6, 8 or 10 PCA components
give 14 to 17 kept pairs a window and a 9% to 10% pass rate, so the choice of 5 doesn't matter much. OPTICS
min_samples 2 / 3 / 4 gives 8 / 14 / 19 kept pairs. We kept 5 components and min_samples 3.

## Files produced

| File | What it holds |
|---|---|
| `results/pairs/selected_pairs.csv` | A6 columns exactly: window_id, method, etf1, etf2, alpha, beta, spread_mean, spread_std, half_life, coint_pvalue, n_crossings, cluster_id, same_group |
| `results/pairs/candidates_all.csv.gz` | Every pair each method considered: the same columns plus selected, reject_reason, and ssd |
| `results/pairs/tests_summary.csv` | Tests run and pairs kept, per window and method |
| `results/pairs/cluster_comparison.csv` | OPTICS vs DBSCAN vs k-means, per window |
| `results/pairs/clusters.csv` | Each ETF's cluster per window and clusterer (for the universe map page in Phase VI) |
| `results/pairs/pair_stats_all.parquet` | Formation statistics for all 145,075 pair-windows (a cache so reruns take seconds) |
| `results/data_quality/` | REPORT.md, etf_history.csv, window_coverage.csv, big_moves.csv |
| `analyst1/` | settings.yaml, data_quality.py, clustering.py, screening.py, select_pairs.py, tests |

## How to re-run and check

```bash
python -m analyst1.data_quality
python -m analyst1.select_pairs            # about 10 seconds using the cache
python -m analyst1.select_pairs --refresh  # recomputes all 145,075 cointegration tests (about 5 minutes on 4 cores)
python -m pytest                           # expect all tests to pass
```

The tests check: a made-up linked pair passes and an unlinked one fails; the file columns match A6; every ml and
coint pair meets all four rules (including positive beta); distance has exactly 20 pairs a window; every ml pair is also a coint pair; and
15 random pairs' beta and std match a fresh fit on their formation window only (no look-ahead).

## Choices made while Lincoln was away (please confirm or change)

1. **Who built it.** Phase II is Syahid's brief, built here on Lincoln's instruction, in `analyst1/` as the plan lays out.
2. **Pair direction.** etf1 is always the alphabetically first ticker, so each pair is tested once, not twice.
3. **candidates_all is gzipped** (`.csv.gz`, 10.5 MB instead of about 40 MB). pandas opens it with `pd.read_csv` as normal.
   One extra column, `ssd`, sits at the end. The A6 columns are unchanged.
4. **Distance baseline kept pure.** It always picks near-duplicates (SPY/IVV/VOO, GLD/IAU, AGG/BND), whose gaps are
   too small to beat costs. That is the classic method, and it loses money for exactly that reason.
   **Lincoln confirmed on 12 Dec 2026: keep it textbook**, and present the near-twin problem as a known limitation.
5. **Pairs are selected for test windows too**, using formation data only. Nobody trades them until the final test.
6. **No cap on pairs per window.** The backtester's 10 slots decide what actually trades.

## Known issues and decisions

- **Negative betas: now rejected (Lincoln, 12 Dec 2026).** 2,313 of the 11,857 cointegration-only pairs (20%) had a
  negative beta, meaning the two ETFs tend to move in opposite directions (for example TLH bonds against XOP oil).
  With equal-dollar legs, a long/short in such a pair doubles the market bet instead of hedging it. The screen now
  requires beta > 0 (`require_positive_beta: true` in `common/config.yaml`, reject reason "beta not positive").
  It removed 8 of 461 ml pairs and 2,313 coint pairs. Distance is unchanged (it has no screen).
- **Near-twin limitation (distance baseline).** Kept textbook on Lincoln's decision; see choice 4 above.
- Low positive betas (for example SHY/VCIT at 0.22) also make equal-dollar legs a poor hedge. This is the agreed limitation (Rule 2).
- The universe review found no changes needed. Funds that closed are not in the list (small survivorship bias).
- Not touched: `common/` (except that Phase III adds files there), `analyst2/`, `data/processed/`.
