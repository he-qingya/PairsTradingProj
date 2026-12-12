# How we pick pairs: a one-page methods note (Analyst 1)

Plain-English summary of Phase II, for the slides and the learning guide. Every number below comes from
`results/pairs/` and `docs/figures/`. The rule numbers themselves live in `common/config.yaml`.

## 1. The universe

100 liquid US ETFs in five groups (sector, country, bond, commodity, broad market), with adjusted daily prices
from 3 Jan 2011 to 4 Dec 2026, downloaded once and frozen. An ETF joins a window only if it has a price on every
day of that window's 12-month formation period. Every window keeps at least 94 of the 100. We use ETFs rather than
single stocks partly because ETFs rarely close, which keeps survivorship bias small (a few closed funds are still
missing from the list).

## 2. PCA: a fingerprint for each ETF

For each formation window we turn prices into daily returns, rescale every ETF to the same "wobble" (so oil funds
don't drown out bond funds), and run PCA with 5 components. PCA finds the few hidden themes that move many ETFs at
once: theme 1 is roughly "the whole market", and later themes pick up things like interest rates, oil or gold.
These 5 themes explain 68% to 85% of all daily movement (77% on average; `phase6_pca_variance.png`). Each ETF's
5 loadings (how strongly it follows each theme) are its fingerprint. Using 6, 8 or 10 themes changed little.

## 3. OPTICS: group ETFs with similar fingerprints

OPTICS looks for tightly packed groups of fingerprints, without being told how many groups to find, and leaves
loners out as "noise". About a third of ETFs fit no group each window and are never paired. Typical groups are all
the bond funds, the energy funds (XLE, XOP, OIH, VDE), the gold and silver funds, and US banks. We compared DBSCAN
and k-means (`phase6_clusterer_comparison.png`). OPTICS gave the tightest groups (silhouette 0.58, against 0.56 and
0.45) and the fewest candidate pairs (158 a window, against 542 and 641). All three had a similar pass rate (about
9% to 10%). The honest reading: clustering mainly removes nonsense candidates. It doesn't make the test easier
to pass.

## 4. The four-rule screen

Inside each group we test every pair, and keep it only if all four hold:

1. **Cointegration** (Engle-Granger p-value below 0.05): the gap between the two log prices keeps returning to its
   average, like a dog on a leash, rather than drifting off.
2. **Half-life between 1 and 60 trading days**: a stretched gap closes halfway back fast enough to trade.
3. **At least 12 mean crossings** in the formation year: the gap actually snaps back often.
4. **Positive beta**: the two ETFs move the same way. With equal-dollar legs, an opposite-moving pair would double
   the market bet instead of hedging it.

alpha, beta, the spread's mean and its standard deviation come from the formation year only and are then frozen.
The pair explorer page shows this: z-scores in the trading window use the saved fit and no future prices.

## 5. The two baselines

- **Distance (textbook, Gatev et al. 2006)**: rescale both prices to start at 1 and pick the 20 pairs whose lines
  stayed closest (smallest sum of squared gaps). No screen. It always picks near-twins (SPY/IVV, GLD/IAU, AGG/BND),
  whose gaps are too small to beat trading costs. We kept it textbook on purpose and present this as a limitation.
- **Cointegration only**: the same four-rule screen on every possible pair, with no clustering.

## 6. Multiple testing: why we cluster first

Cointegration-only runs about 4,800 tests a window. At a 5% bar, about 240 pairs would pass by luck alone, out of
about 320 kept. Many of those are flukes, such as long bonds against oil drillers. Clustering first cuts this to
about 160 tests a window (about 8 lucky passes expected) and keeps about 15 pairs, 83% of them from the same ETF
group. Across all 30 windows: 453 ML pairs, 9,544 cointegration-only pairs and 600 distance pairs
(`docs/figures/multiple_testing.png`).

## 7. What this does and doesn't show

The pair-selection step is careful and leak-free. It doesn't make the strategy profitable: in the one final test
(2024 to 4 Dec 2026), ML pairs with no filter lost 7.43% and nothing beat cash reliably after costs. A pair that
passes every test can still break apart in the trading window. See EEM/IEMG in W19 on the pair explorer, where
the gap ran past the stop-loss and kept going. Equal-dollar legs are also an imperfect hedge when beta is far
from 1. Beta-weighted sizing is future work.
