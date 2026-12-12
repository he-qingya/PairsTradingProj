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

## 12 Dec 2026 · Phase II review · Lincoln: reject pairs whose ETFs move in opposite directions

**Challenge:** our pairs trade is meant to be a hedge. We buy one ETF and short the other with the same dollars, so if
the whole market rises or falls, one leg gains roughly what the other loses, and all that's left is the bet on the gap
closing. That only works when the two ETFs move the same way (a positive beta). One in five pairs found by the
cointegration-only baseline had a negative beta: the two ETFs tend to move in opposite directions, such as long-term
bonds (TLH) against oil drillers (XOP). In such a pair, buying one and shorting the other doesn't cancel the market. It
doubles the market bet. These pairs passed the statistics test, but mostly by luck, because testing about 4,800 pairs
at a 5% bar lets about 240 flukes through each window.
**Chose:** a fourth rule in the pair screen: beta must be positive. It is the setting `require_positive_beta: true`
in `common/config.yaml`, and rejected pairs show the reason "beta not positive".
**Why:** a pairs trade that isn't hedged isn't a pairs trade. The rule is decided from the formation year only, so it
uses no future data. It also fits our equal-dollar decision: with equal-dollar legs, a negative beta is the worst case.
**Effect:** it removed 8 of 461 PCA + OPTICS pairs (clustering had already kept almost all of them out) and 2,313 of
11,857 cointegration-only pairs. The distance baseline has no screen, so it didn't change.
**Surprise (honest result):** returns got slightly worse, not better. On validation (2021 to 2023, 1x costs),
cointegration-only went from -19.1% to -22.8% and the PCA + OPTICS pairs from -0.5% to -1.0% (4 fewer trades). Training
results for the PCA + OPTICS pairs didn't change. The removed pairs happened to make a little money, but they did so by
taking market risk, not by betting on a gap closing. We keep the rule because it makes the strategy what it claims to
be, and the change in return is small next to the noise. Good slide point: we didn't pick rules by which one scored best.

## 12 Dec 2026 · Phase II review · Lincoln: the distance baseline stays textbook, and its flaw is a limitation

**Challenge:** the distance method (Gatev et al., 2006) picks the 20 pairs whose price lines stayed closest. In our
universe that always means near-twins: two funds that track the same index, such as SPY and IVV (both the S&P 500),
GLD and IAU (both gold) or AGG and BND (both US bonds). Their gaps are tiny, often smaller than our trading fees, so
the method loses money steadily (-19.6% in training, -3.9% in validation). We could make it look better by first
dropping same-index twins.
**Chose:** keep it exactly as the textbook describes.
**Why:** a baseline is a fixed yardstick. If we quietly improve the method we are trying to beat, the comparison
stops being honest, and a judge could fairly ask whether we tuned the competition. Its weakness is itself a finding:
"closest prices" is not the same as "a gap worth trading after costs", which is why our screen asks for a real
mean-reversion speed (half-life) and enough crossings instead.
**Rejected:** a "distance without twins" variant. It is listed as future work.
**Limitation to present:** our 100-ETF universe includes several funds that track the same index. That makes the
distance baseline weaker than it would be on a universe of individual stocks, so its result here understates the
textbook method in general.

## 12 Dec 2026 · Phase IV · Qingya's Codex: build labels from the shared trade lifecycle

**Tried:** generate every fresh two-sigma crossing from the frozen selected pairs in training and validation, before
portfolio capacity or the ML filter removes any signal. Features use only formation data and price/VIX observations
through the signal close. For correlation stability, we used the standard deviation of trailing 20-session
correlations over the latest 60 sessions; the B3 brief specifies stability but not that inner lookback.

**Chose:** `common.pair_zscore`, `signal_days`, `first_exit` and `make_opp_id` define the opportunities and labels. A
window-end close is a zero label, because it has not converged before stop or timeout. All seven trading-rule numbers
come from `common/config.yaml`; feature lookbacks are recorded separately in `analyst2/feature_config.json`.

**Why:** the model must learn the same signal and outcome the shared backtester later evaluates, and its features
must be knowable at the decision close.

**Surprise:** 33,053 train/validation crossings appeared across all three methods, far more than the proposal's
"several hundred" guess. Only 1,407 are from the PCA + OPTICS selected pairs used to train the filter (1,013 train,
394 validation). There were no duplicate IDs or missing feature values. All 566 actually executed unfiltered ML trades
in train/validation matched their generated opportunity's label, exit reason and exit date.

## 12 Dec 2026 · Phase IV · Qingya's Codex: guard against a four-trade validation winner

**Tried:** logistic regression at three C values and XGBoost at depths 2 and 3, then thresholds 0.3 to 0.8 on
2021–2023 after-cost backtests. We also checked what would happen if the earlier Analyst 2 scaffold's minimum of 20
executed validation trades were relaxed to one. No 2024+ test window was run.

**Chose:** retain the pre-existing 20-trade eligibility rule and pick the highest validation Sharpe among eligible
model/threshold combinations: XGBoost depth 3 at threshold 0.30, with 27 trades. Lincoln should review this modeling
guard before freezing the config; it is not one of the seven strategy rules.

**Why:** with the minimum relaxed, the top Sharpe came from just four trades (XGBoost depth 2 at 0.40). That is too
fragile to use as the team's model. Even depth 3 at 0.40 had only 14 trades, below the recorded floor.

**Rejected:** the four-trade model and the 14-trade threshold, despite their higher validation Sharpes. Choosing a
threshold on a tiny handful of trades would overstate the evidence.

**Surprise:** the selected filter returned +0.70% over three validation years after costs, compared with −1.00% for
the same pairs unfiltered and 0% for cash. Its ROC-AUC was only 0.576, Brier score 0.191, and precision at the trading
threshold 28.3%, so the classification edge is modest. The SHAP chart under `results/phase4/` ranks days since window
start, half-life and spread standard deviation highest, but those are model associations, not causes of convergence.
The validation gain was found during model selection and must not be presented as a final test result.

## 12 Dec 2026 · Phase IV review · Qingya's Codex: random filters explain the validation gain

**Tried:** following Lincoln's PR review, replace the model probability on each of the 394 validation signals with
an independent uniform random score. Keep the top 30 scored signals per run, then replay the shared backtester with
1× costs for 200 fixed seeds starting at 20261212. A count-only pilot chose 30 eligible signals to give roughly the
model's 27 executed trades; no return was used to choose that count. The model, threshold and 2024+ test years were
untouched.

**Chose:** save every seed's executed trade count, return and Sharpe in `results/phase4/random_filter_runs.csv`, plus
the summary and a small reproducibility test. Repeat the same comparison in Phase V after Lincoln freezes the config.

**Why:** comparing +0.70% with the unfiltered −1.00% also compares 27 trades with 157 trades. A count-matched random
filter checks whether the model's probability ranking adds value beyond taking fewer signals.

**Surprise:** random filters averaged **27.1 executed trades**, **+0.66% return** and **+0.232 Sharpe**; **96 of 200
(48%)** returned more than the model's +0.70%. This reproducible result differs from Lincoln's quick estimate of
about +1.0% and 60%, but points to the same conclusion: the validation gain over the unfiltered pairs does not
demonstrate model-specific skill. We corrected the report and handoff rather than claiming an edge.

## 12 Dec 2026 · Phase IV review · Lincoln: keep the 20-trade minimum, merge CP4 and freeze the config

**Challenge:** Qingya's model choice depended on a rule from her earlier scaffold: a model and threshold only count if
they made at least 20 trades in validation. Without it, the "best" choice was a model that made 4 trades. With a
stricter 30-trade rule, the winner would switch to a losing logistic regression. So this one setting changes the
answer, and we had to decide it openly.
**Chose:** keep 20, merge Phase IV (CP4) and freeze `common/config.yaml` together with the saved model, threshold and
feature list. A new test (`common/tests/test_config_frozen.py`) fails if any of them changes, and the default
`pytest` run now includes Qingya's `analyst2/tests`.
**Why:** judging a model on 4 trades is like judging a shooter on 4 shots: mostly luck. The 20-trade rule was written
before anyone saw results, which is what makes it fair. Changing it after seeing results would be cherry-picking.
**Also learned in review:** the filter's +0.70% beat the unfiltered pairs' -1.0%, but random filters with the same
number of trades did about as well (+0.66% on average). Trading less helped; the model's ranking did not add a
proven edge. We kept the result and say so plainly rather than retuning to make the model look better.
**Rejected:** dropping the minimum (4-trade winner), raising it after the fact, and retraining with more thresholds
on the same validation years (more searching on the same data would only make the validation number less honest).

## 12 Dec 2026 · Phase V · Qingya's Codex: frozen final test fell below cash

**Tried:** after Lincoln's “config frozen, go,” verified the frozen config, model, threshold and features, then ran
the six 2024–4 Dec 2026 test windows once through the shared backtester. Compared the frozen ML filter with cash,
distance, cointegration and unfiltered ML pairs at 1×, 2× and 4× costs. Scored 398 ML opportunities without fitting
the model or changing its threshold. Saved all trades, equity, metrics and a manifest before making charts.

**Chose:** report the frozen 1× filtered return of **−1.68%**, Sharpe **−0.506**, drawdown **−2.97%** and 31 trades
as a failed final test. Cash returned **0%** and cointegration-only **+1.55%**. The same ML pairs unfiltered returned
**−7.43%**, but made 167 trades; the smaller filtered loss does not prove the scores added value.

**Why:** validation was used to choose the model, so only the untouched test can check whether that choice held up.
The final result must stay visible even when it conflicts with the earlier +0.70% validation return.

**Rejected:** retraining, threshold changes, extra selection rules or a second test campaign after seeing the loss.
Higher costs made the filtered return worse: **−2.45% at 2×** and **−4.00% at 4×**.

**Surprise:** the test ROC-AUC was **0.511**, close to chance. A SHAP sample still shows which features influenced
the frozen model, especially days since window start, spread standard deviation, 60-day correlation and half-life,
but that influence was not a demonstrated trading edge. The figures are in `results/phase5/`.

## 12 Dec 2026 · Phase V · Qingya's Codex: random filters outperformed the frozen model

**Tried:** used the Phase IV ratio of 30 eligible random signals to 27 executed model trades to set 34 eligible
signals for the 31-trade test model. Gave all test ML opportunities fixed-seed random scores and ran the same shared
backtester 200 times at 1× costs. The count rule was fixed before inspecting random-run returns.

**Chose:** save all 200 runs and report their **30.67 average executed trades**, **−0.80% mean return** and
**−0.263 mean Sharpe**. **143 of 200 runs (71.5%)** beat the model's −1.68% return.

**Why:** the model took far fewer trades than the unfiltered strategy; matching trade counts helps test whether
its ranking, rather than mere trade reduction, added value.

**Rejected:** treating the filter's smaller loss than unfiltered ML pairs as success, or choosing a more flattering
random seed. These 200 runs are a diagnostic, not a formal significance test.

**Surprise:** the test-period random-filter average exceeded the frozen model by 0.88 percentage points, unlike
the near tie on validation. The final presentation should say the evidence does not support model ranking skill.

## 12 Dec 2026 · Phase VII · Lincoln: write a contract for the Phase VI pages instead of building them

**Challenge:** the app needs Syahid's pages (universe map, pair explorer, heatmap) by the 14 Dec submission, and
Phase VI had not started. Building them ourselves "just in case" would cost time and could clash with his work.
**Chose:** build the app shell now, with tidy "Coming soon" placeholders in the exact files Syahid owns, and write
`handoff/PHASE_6_SPEC.md`: file names, the functions each page needs, which saved files they may read, the rules,
the tests, and a cutoff of **13 Dec, 2 PM Singapore time**. A smoke test (`app/tests/test_app_smoke.py`) runs every
page headlessly, so his pages are checked the moment they land.
**Why:** a clear contract lets Syahid work alone without breaking anything else, and keeps the app shippable either
way. If the pages don't arrive by the cutoff, Lincoln's Claude builds them from the same spec.
**Rejected:** building the pages twice (wasted effort), and letting each page load data its own way (slow, and
easy to break the "read saved files only" rule).

## 12 Dec 2026 · Phase VII · Lincoln: leakage review passed, and made permanent as tests

**Tried:** seven checks that the future never leaked into a past decision: windows never overlap; 120 random pairs
refitted on formation prices only match the saved numbers exactly; all 5,244 saved trades enter at the next day's
open after the signal; z at each signal comes from the frozen formation fit; a "scramble test" that randomises all
prices after a date and confirms no earlier feature changes; the model's 1,013 training rows are exactly the purged
set; and the final test used the frozen model file (hash match).
**Chose:** keep all seven as automatic tests (`common/tests/test_leakage.py`) and write them up in plain English in
`docs/LEAKAGE_REVIEW.md`.
**Surprise:** the purge rule never had anything to remove. The last training window force-closes every trade on
31 Dec 2020, so no training outcome could end after the cutoff. Safe by design.
**Limitations noted (not leakage):** survivorship bias in the ETF list, and validation reused to pick both the model
and the threshold.

## 12 Dec 2026 · Phase VII · Lincoln: add t-stats to answer "is it more than luck?"

**Tried:** a t-stat of the average daily return for every strategy, period and cost level, computed read-only from
the saved equity curves (`python -m scripts.t_stats` → `results/stats/t_stats.csv`). Two versions: the simple one,
and Newey-West, which allows for neighbouring days being linked because one trade lasts up to 20 days.
**Chose:** show the Newey-West t-stat and p-value on the backtest page and in the README.
**Why:** Sharpe tells you return per unit of risk; the t-stat tells you whether you can trust it. Rule of thumb:
t ≈ Sharpe × √years, so even a decent Sharpe over 3 years is weak evidence.
**Result:** no strategy is significantly above zero in any period (largest t = 0.62, ML pairs unfiltered on train).
Our filter on the test: t = -0.90, p = 0.37. Distance is significantly negative everywhere (test t = -7.6): fees.
**Rejected:** recomputing anything from scratch or touching the test run; this only re-reads saved curves.

## 12 Dec 2026 · Phase VII · Lincoln: host on Streamlit Community Cloud, keep a Dockerfile for Cloud Run

**Challenge:** the proposal said Docker on Google Cloud Run, which needs a billing account and more setup, with two
days left.
**Chose:** deploy on Streamlit Community Cloud (free, deploys straight from the GitHub repo), and ship a tested
`Dockerfile` so the same app is "Cloud Run ready" (`gcloud run deploy --source .`).
**Surprise:** opening a page by direct link (e.g. `/backtest`) on a fresh server crashed, because Streamlit's older
automatic page mode kicks in when the start file sits next to a `pages/` folder. Fix: start the app from
`streamlit_app.py` at the repo root, which runs `app/Home.py`. Tested by opening deep links first.
**Rejected:** Cloud Run as the main host (billing and setup risk before the deadline), and a separate FastAPI layer
(out of scope per the plan).

## 12 Dec 2026 · Phase VI · Syahid: draw trade markers where the rule fired, not where the trade filled

**Tried:** placed the pair explorer's entry and exit markers on the fill days (entry_date, exit_date), using that day's
closing z.
**Chose:** place them on the signal days instead (signal_date with signal_z, exit_signal_date with exit_z), with the fill
date in the hover text.
**Why:** on the fill day, z has already moved overnight, so some entry triangles sat at z ≈ 1.4, inside the ±2 entry
line. That looks like the backtester broke its own rule when it didn't. On the signal day, every triangle sits on or past
±2 and every converge cross sits inside ±0.5, which matches Rules 3 and 4 at a glance.
**Rejected:** drawing both points with a line between them (too busy for a demo).

## 12 Dec 2026 · Phase VI · Syahid: show the pair that broke, not just pairs that worked

**Tried:** looking for a "nice" default pair for the explorer.
**Chose:** sort each window's pairs by how many trades they had, and point the demo at EEM/IEMG in W19. It passes every
screen (beta 0.97, half-life 2 days, p < 0.001), then the gap runs to z ≈ −6 in spring 2021 and the stop-loss fires.
The slide example (EWH/MCHI, W14, training years) has three converges, a timeout and a stop that wipes out all the gains.
**Why:** the final test was an honest negative, so the pages should explain why: a pair can be statistically perfect
in the formation year and still break apart once trading starts.
**Rejected:** cherry-picking a profitable pair for the slides.

## 12 Dec 2026 · Phase VI · Syahid: the page smoke test misses syntax errors

**Surprise:** a typo (an f-string split across two lines) broke the pair explorer, and `python -m pytest` still passed.
Streamlit's `AppTest` swallows compile errors: `at.exception` stays empty. I only caught it by opening the page in a
browser.
**Chose:** add a test in `analyst1/tests/` that compiles each of my three pages and checks that it draws its title. I
proved it fails on the broken file. I flagged it in `handoff/PHASE_6.md` so Lincoln can add the same check to
`app/tests/test_app_smoke.py` for every page.
**Rejected:** editing `app/tests/` myself (not my folder).

## 12 Dec 2026 · Phase VI · Syahid: slide figures in matplotlib, not Plotly

**Chose:** the app uses Plotly (interactive), and `analyst1/make_figures.py` uses matplotlib for the PNGs.
**Why:** saving Plotly charts as images needs the `kaleido` package, which isn't in `requirements.txt`. Matplotlib is
already pinned, so no new package was needed.

## 12 Dec 2026 · Research (post-hoc) · Lincoln's Claude: the edge is real but smaller than the fees

**Challenge:** the final test lost money and the trade filter showed no skill. Before trying to "fix" anything,
we needed to know *where* the money goes. Lincoln asked for a full diagnosis, on train and validation years only.
**Tried:** replayed every 2012-2023 signal on its own with the frozen rules and costs, and split each trade into
gross profit (before costs), trading fees and borrow fees (`research/01_diagnose.py`). It reproduces the official
baseline trades to the cent.
**Found:** our PCA+OPTICS pairs make about **USD 2 to 5 per trade before costs**, on USD 1,000 legs. Fees and borrow
take about **USD 2.50**. The cointegration-only and distance pairs make about **zero** before costs. A third of
signals hit the stop (about USD 14 lost each), only a quarter converge (USD 15 to 26 gained each). Trades whose
expected gap is under 5 times the USD 2 fee lose in both periods; trades over 10 times the fee make money in both.
**Why it matters:** the problem is not mainly the ML filter. It is that most gaps are too small to pay for the
trade. That is also why the 2x and 4x cost stress tests hurt so much.
**Surprise:** on average only 2.4 to 2.7 of our 10 slots are in use, so most of the account sits idle.
Charts: `research/figures/01_gross_vs_net.png`, `01_net_by_gap.png`, `01_exits.png`.


## 12 Dec 2026 · Research (post-hoc) · Lincoln's Claude: 87 tries, picked on train, checked on validation

**Tried:** 28 one-at-a-time ideas (thresholds, cost-aware entry, dropping near-twins, half-life and cointegration
filters, mid-window re-checks, beta-weighted and volatility-scaled legs, rolling and Kalman hedge ratios, VIX and
trend filters, two combos) plus 55 cells of entry/stop and exit/timeout grids, each on train and validation, at 1x
and 2x costs, and on the cointegration-only pairs as a second check. Every run is logged in
`research/out/variant_log.csv`: 87 distinct configurations in all.
**Chose:** a selection rule that looks at train only (best train Sharpe, at least 150 trades, still profitable at
2x costs). It picked **cost-aware entry: only trade if the expected gap is at least 10 times the round-trip fee**.
On validation it cut the loss from -1.0% to -0.3%, and at 2x costs from -5.0% to -0.6%.
**Why:** choosing on the same years you report is how backtests fool people. We also computed a **deflated
Sharpe**, which corrects for having tried 87 things: **0.19**, far from the 0.95 that would be convincing.
**Rejected:** the grid's train-best cell (stop at 3.0 instead of 3.5): +6.1% on train but -3.1% on validation,
worse than the frozen rule. A textbook case of overfitting, shown in `research/figures/02_grid_A.png`.
**Surprise:** of the 22 ideas that beat the frozen rules on train, only 41% had a positive Sharpe on validation.
Chart: `research/figures/05_train_vs_val.png`.


## 12 Dec 2026 · Research (post-hoc) · Lincoln's Claude: beta-weighted legs and Kalman hedging made it worse

**Tried:** the two "textbook" upgrades we had listed as future work: legs sized by the hedge ratio (beta) instead
of equal dollars, and a hedge ratio that updates daily (rolling regression and a Kalman filter).
**Found:** beta-weighted legs were worse in every check (train -2.8%, validation -2.1%, against +3.4% and -1.0%).
The Kalman filter was much worse (-8% to -25% on train): it adapts so fast that it trades day-to-day noise, about
twice as often, with gaps too small to pay the fees. A slower 120-day rolling hedge was mixed (good on our pairs,
bad on the cointegration pairs).
**Why:** a beta fitted on one year of prices is noisy, so sizing by it adds a bet on that noise. For similar ETFs,
equal dollars (a beta of 1) is the sturdier hedge. This supports our 11 Dec equal-dollar decision with evidence,
and answers the obvious Q&A question.


## 12 Dec 2026 · Research (post-hoc) · Lincoln's Claude: predicting "profitable" beats predicting "converges"

**Tried:** retrained the trade filter on 2012-2020 with the target "net profit after costs > 0" (meta-labelling)
instead of "converges before stop or timeout", with 5 extra features (including the expected gap in dollars).
The frozen Phase IV model was only read, never refit (`research/04_meta_label.py`).
**Found:** on 2021-2023, a simple logistic regression with the new target ranked profitable trades much better
(AUC 0.63 against 0.52 for the frozen model) and returned +2.6% against +0.7%. But 34% of random filters with the
same trade count still beat it, so it is a promising direction, not proof.
**Why it matters:** the original label rewarded convergence even when the gap was too small to pay the fees. The
model was answering the wrong question.


## 12 Dec 2026 · Research (post-hoc) · Lincoln's Claude: one labelled second look, and a recommendation to change nothing

**Challenge:** should we switch the official strategy to cost-aware entry before the 14 Dec submission?
**Tried:** one **second look** at 2024 to 4 Dec 2026 for the variant picked on train, after committing the pick to
git so it could not depend on these years. It is labelled a second look, not a test, because we had already seen
the Phase V results. The frozen rules reproduced the official -7.43% exactly.
**Found:** cost-aware entry lost **-6.1%** against **-7.4%**, and **-5.3%** against **-11.6%** at 2x costs. It loses
less, mostly by skipping hopeless trades, but 58 of its 113 trades still hit the stop.
**Recommended (for Lincoln to confirm):** keep the official build, config and model exactly as frozen. Present the research as the "diagnose and
optimise" chapter, with cost-aware entry and a "profitable after costs" ML target as the lead future work, to be
tested on new unseen data.
**Why:** any rule change now could only be checked on years we have already seen. That is the data snooping we
have avoided all along, and graders will value the honest process more than a prettier number.
**Rejected:** re-running the official final test with new rules; tuning further on the second-look years.
Full report: `research/REPORT.md`. Chart: `research/figures/07_summary.png`.

## 12 Dec 2026 · Phase VII · Lincoln: turn the app from a showcase into a tool (Pair lab)

**Challenge:** the deployed app explained our research well, but apart from the what-if explorer, a visitor could
only look. Lincoln wanted something people can actually use.
**Chose:** a **Pair lab** page. Anyone picks two of our 100 ETFs and a 12-month learning period; the lab runs our
exact 4-rule screen, draws the gap's z-score, and trades the following months with our rules and costs through the
shared backtester. A second tab tests every pair in an ETF group, showing how many pass and how many would pass by
luck. Tests check that it reproduces a saved Phase II pair and a saved validation trade to the cent.
**Why this tool, not live signals:** our final test found no model edge, so a live "trade this now" screener would
overclaim. Live prices would also break the no-download rule, and free cloud hosts are often blocked by Yahoo,
which could break the live demo. A lab that teaches people to test pairs fits our honest result.
**Surprise:** in the default example (EEM / FXI, 2022) a "gap closed" trade lost money and a "stop-loss" trade made
money. With equal-dollar legs and a beta of 0.37, profit depends on the market move as well as the gap. The page
now explains this, and it's a good demo of our equal-dollar limitation.
**Rejected:** live daily prices (rule break, demo risk), and letting the lab score signals with the model (it would
need the feature pipeline at runtime and the model showed no skill).

## 12 Dec 2026 · Phase VIII · Lincoln's Claude: one chart script, a learning guide and a deck built from the diary

**Challenge:** the presentation has to show judges our thought process in order (build, weak alpha, diagnose,
optimise, honest result), while the team needs every concept in plain English to present and answer questions.
**Chose:** two audiences, two outputs. The learning guide (`docs/LEARNING_GUIDE.md`) explains every phase as what we
did, concepts in plain English, our thought process and what came out, with 21 likely judge questions. The deck
(`docs/slides/`) is written for judges who know the concepts: one message per slide, speaker notes for each
presenter, and every other chart in a 21-slide appendix. `docs/PRESENTER_SCRIPT.md` has the running order, the demo
walkthrough and the backup plan.
**Why:** every chart comes from one rerunnable script (`python -m scripts.presentation_figures`) that only reads
saved files, so a grader can check that each picture matches the results. Nothing is refitted or rerun.
**Rejected:** putting plain-English explanations on the slides (judges know the terms; it costs time), and
re-plotting the research charts that `research/` already makes (they are copied instead).

## 12 Dec 2026 · Phase VIII · Lincoln's Claude: restyle the deck so it reads like ours, not a template

**Challenge.** The first deck looked machine-made: the same title-bullets-chart layout on every slide, colon titles, cards and circles, and a different colour for every strategy.

**What we did.** Lincoln asked for a clean finance style. Every slide is now white with one accent colour. Our strategy is drawn in that accent and every baseline in grey, in the native charts and in every matplotlib chart. Titles state the finding. Comparisons, rules and results moved from bullet lists into tables, and some slides are now just big numbers or one full-width chart. The text and speaker notes got a plain-language pass that strips stock phrases. The main deck has 25 slides, because the headline chart got its own slide. No number changed: everything still comes from `deck_data.json` and the saved results.

**Why.** Judges read the design before the content. One accent colour lets them spot our line on any chart without a legend, and tables are faster to scan than bullets when we compare strategies.

## 13 Dec 2026 · Phase VIII · Lincoln's Claude: present the method step by step, with no appendix

**Challenge.** The restyled deck told judges what we found but not how we got there, half the evidence sat in a 30-slide appendix nobody would see, and the long finding-style titles made the slides hard to scan.

**What we did.** Lincoln asked for a methodology talk: first we did A, how and why, then B. The deck now runs in 11 steps (problem, data and safeguards, grouping, pair selection, backtester, baseline, ML filter, final test, diagnose and optimise, live demo, learnings) over 44 slides. Each slide has a short title, a "Key finding" box that says what the slide is there to show (only on chart slides), and one or two charts or a table, centred. The first slide of each step has HOW and WHY one-liners; the explanation is in the speaker notes. Every former appendix chart is now in the body, and nine comparisons are drawn natively in PowerPoint from `deck_data.json` (multiple testing, the funnel, models tried, filter on and off, final test, test cost stress, exits, variants, cost-aware entry). The data step has its own safeguards table: look-ahead, next-day execution, feature and label leakage, a sealed test, frozen data, and survivorship bias marked as not fixed. The presenter script's running order was rebuilt to match, with eight "skip if long" slides that bring 20 minutes down to about 18.

**Why.** The brief grades the method as much as the result, and a judge who sees the safeguards and the random-filter test before the final number trusts the final number more. Short titles plus a key-finding box keep each slide to one point.

**Rejected.** Keeping an appendix (Lincoln: everything in the body), and reusing charts that duplicate another one (Syahid's PCA and clusterer copies, the baseline equity curve, the research originals that the native charts redraw).

## 13 Dec 2026 · Phase VIII · Lincoln's Claude: merge slides that make the same point

**Challenge.** At 44 slides, some ideas were split over two slides that a presenter would explain in one go, for example the two tuning heatmaps.

**What we did.** Lincoln asked to put two slides on one page only where the content truly overlaps, and pointed to a case-competition deck that groups content into titled blocks. Five pairs were merged, each into two side-by-side panels with a header bar and a one-line takeaway in a dashed box: the two example trades, final test results with cost stress, equity with year-by-year returns, profit per trade with profit by exit type, and the two tuning heatmaps. The deck went from 44 to 39 slides and the talk from about 20:20 to about 20:00 (about 18:15 with the skip list). Every chart is still used.

**Why.** One setting, one slide: the presenter makes the point once and the judge sees all the evidence together. Other slides stayed separate because each makes a different point.
