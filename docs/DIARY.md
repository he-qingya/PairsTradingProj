# Decision diary

A dated, plain-English record of what we tried, what we chose, why, what we rejected, and anything that
surprised us. It is the raw material for the "how we built it" part of the slides and the learning guide.

**How to add an entry (every phase owner's Claude does this):** add a new entry at the bottom with the date
(Singapore time), the phase and the person. Use the five headings below and leave out any that don't apply.
Link charts saved under `docs/figures/` or `results/`. Never rewrite an older entry; add a new one that corrects it.

```
## <date> · Phase <N> · <person>: <one-line title>
**Tried:** ...
**Chose:** ...
**Why:** ...
**Rejected:** ...
**Surprise:** ... (with a chart if there is one)
```

---

## 11 Dec 2026 · Planning · Lincoln: cut the scope to fit 3 days

**Chose:** build only the core: data, rolling windows, PCA + clustering + cointegration pair selection, two
classic baselines, one shared backtester with costs, a trade filter (logistic regression and XGBoost), one final
test, SHAP, and a Streamlit app in the cloud.
**Why:** a smaller system that works end to end and gives honest results beats a big one that is half finished.
**Rejected (future-work slide):** live LLM news trading, a strategy replay page, a daily cloud scheduler job, a separate
FastAPI layer, random forest, and a Kalman filter hedge ratio. The news page stays as a forward-only demo with no
effect on any result.

## 11 Dec 2026 · Planning · Lincoln: equal-dollar legs, kept on purpose

**Tried:** comparing equal-dollar sizing ($1,000 each side) with beta-weighted sizing (for example $1,000 against $1,500).
**Chose:** equal dollars.
**Why:** it is what the approved proposal specified, it is simple to explain and check by hand, and most pairs are close
substitutes with beta near 1.
**Rejected:** beta-weighted sizing, listed as future work.
**Limitation to present:** when beta is far from 1 the legs don't fully cancel. With beta 1.5, a 2% market rise loses
$10 even though the gap we bet on didn't move.

## 11 Dec 2026 · Planning · Lincoln: one frozen dataset, one rulebook, phases in order

**Chose:** only the Tech Lead downloads data, once, and commits it. Everyone else loads those files. Seven locked
rules (A3) define every trade. The team works in sequential phases, each ending at a reviewed checkpoint.
**Why:** three separate downloads would give three slightly different datasets and results that don't match.
One rulebook means the labels, the backtester and the app all agree. Phases in order mean nobody waits or guesses.
**Rejected:** everyone building in parallel against guessed file formats.

## 11 Dec 2026 · Phase I · Lincoln: a 100-ETF universe, frozen 2011 to 4 Dec 2026

**Chose:** 100 liquid US ETFs in five groups (34 sector, 26 country, 16 broad market, 14 bond, 10 commodity), adjusted
open and close prices plus VIX, 4,005 trading days. 30 rolling windows: 18 train, 6 validation, 6 test.
**Why:** the top of the planned 80 to 100 range gives more candidate pairs. Near-duplicates (SPY/IVV/VOO, GLD/IAU)
were kept on purpose because they are the clearest examples of why the pair screen exists.
**Rejected:** funds that later closed (such as RSX, Russia), which leaves a small survivorship bias.
**Surprise:** some 2026 one-day moves are large (SLV -29% on 30 Jan 2026). They were kept and flagged for review.

## 12 Dec 2026 · Planning · Lincoln: Lincoln's Claude builds Phases II and III, Syahid takes Phase VI

**Chose:** Lincoln's Claude builds pair selection (Phase II) and the backtester (Phase III) back to back. Syahid builds
the app pages (Phase VI) from the saved pair files.
**Why:** it keeps the critical path moving while the repo moves to Lincoln's GitHub organisation.

## 12 Dec 2026 · Phase II · Lincoln's Claude: PCA with 5 components, OPTICS as the clusterer

**Tried:** 5, 6, 8 and 10 PCA components, and OPTICS with min_samples 2, 3 and 4. Checked on training windows only,
so nothing was tuned on validation or test data.
**Chose:** 5 components (they explain 77% of daily movement on average) and min_samples 3.
**Why:** results barely changed with the number of components (14 to 17 kept pairs a window, 9% to 10% pass rate),
so the simplest choice wins. min_samples 3 gives clusters of a sensible size.
**Rejected:** DBSCAN and k-means as the main method. Over 30 windows OPTICS gave the tightest groups (silhouette 0.58,
against 0.56 and 0.45) and needed the fewest tests (158 a window, against 542 and 641). k-means forces every ETF into a
group, including loners. See `results/pairs/cluster_comparison.csv`.
**Surprise:** the clusters look like what a human would draw: all bond funds together, the energy ETFs together, gold
and silver together, US banks together.

## 12 Dec 2026 · Phase II · Lincoln's Claude: testing every pair breeds flukes

**Tried:** the cointegration-only baseline, which runs the same screen on every possible pair (about 4,800 a window).
**Chose:** keep it as a baseline, and record how many tests each method runs.
**Why:** at a 5% bar, about 240 pairs a window would pass by luck alone, so many of its pairs are nonsense, such as long
bonds (TLH) against oil drillers (XOP). Clustering first cuts the tests about 30-fold, and 82% of the kept pairs come
from the same ETF group, against 24% without clustering.
**Surprise:** the pass rate inside clusters (9.4%) is only a little higher than across all pairs (8.2%). Clustering's
value is in removing nonsense candidates, not in making the test easier to pass.
**Surprise 2:** 1 in 5 cointegration-only pairs has a negative beta (the two ETFs move in opposite directions), against
8 of 461 clustered pairs. With equal-dollar legs, such a "pair" is a doubled market bet, not a hedge. Raised with
Lincoln as an open question: should the screen require a positive beta?

![Multiple testing](figures/multiple_testing.png)

## 12 Dec 2026 · Phase II · Lincoln's Claude: the distance baseline kept in its classic form

**Chose:** the classic distance method exactly as described: the 20 pairs with the smallest gap between rescaled prices.
**Why:** it is the textbook baseline (Gatev et al., 2006) and must not be quietly improved.
**Surprise:** it always picks near-twins such as SPY/IVV, IVV/VOO, GLD/IAU and AGG/BND (each picked in all 30 windows).
Their gaps are smaller than the trading fees, so it loses money steadily. An open question for Lincoln: a fairer variant
would drop same-index duplicates first.

## 12 Dec 2026 · Phase III · Lincoln's Claude: how the backtester reads Rule 4

**Chose:** a signal is the day |z| moves from 2 or less to above 2. If a signal misses out on a slot, it is gone and the
pair waits for its next crossing. The 20-day timeout counts from the signal day, matching the label. Test windows are
locked unless the final run asks for them.
**Why:** this is the simplest reading of "come back inside 2 and cross out again", and it makes one stretched gap one bet.
**Rejected:** letting a skipped signal try again the next day, which would count the same stretch twice.

## 12 Dec 2026 · Phase III · Lincoln's Claude: first baseline scoreboard (train and validation only)

**Result:** with $10,000 and 1x costs, the PCA + OPTICS pairs (no filter yet) made +3.4% over 2012 to 2020 (Sharpe 0.20)
and -0.5% over 2021 to 2023. Cointegration-only made -8.3% and -19.1% with deep swings. Distance made -19.6% and -3.9%.
Cash made 0%.
**Why it matters:** better pair choice clearly helps, but no strategy beats cash on validation after costs yet. The trade
filter (Phase IV) has to earn its place by skipping signals that are unlikely to converge. Only 1 in 4 ML-pair trades
converge, and 31% hit the stop.
**Surprise:** costs dominate. At 2x costs every strategy loses on both periods, and at 4x the cointegration-only account
would have been wiped out during training.

![Baseline equity curves](../results/baselines/equity_curves.png)
