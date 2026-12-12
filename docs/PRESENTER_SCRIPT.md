# ETF Pairs Arbitrage: Presenter Script

13 Dec 2026 · Lincoln You (Tech Lead), with Lincoln's Claude

The talk runs about 20 minutes plus 5 minutes of Q&A (about 18 with the skip list): Lincoln opens, covers data, the backtester, the research and the close (about 10.75 minutes), Syahid covers grouping, pair selection and the live demo (about 5 minutes), and Qingya covers the ML filter and the final test (about 4.75 minutes). Every slide's full speaking notes are in the deck's speaker notes; this page is the running order, the demo walkthrough and the backup plan.

## Running order

The deck walks through the method in 11 steps: what we did, how, and why, then the next step. Each step opens with a slide that has HOW and WHY one-liners at the bottom; the explanations are spoken, not written on the slides.

| Slide | Step | Title | Presenter | Time | Hand-off line |
| --- | --- | --- | --- | --- | --- |
| 1 |  | Cover | Lincoln | 0:20 |  |
| 2 |  | Our approach in 11 steps | Lincoln | 0:30 |  |
| 3 | 1 | The trade we automate | Lincoln | 0:40 |  |
| 4 | 1 | How the system fits together | Lincoln | 0:20 |  |
| 5 | 2 | ETF universe | Lincoln | 0:20 |  |
| 6 | 2 | Rolling windows | Lincoln | 0:25 |  |
| 7 | 2 | Safeguards against fooling ourselves | Lincoln | 0:35 | "Syahid will show how we grouped the 100 ETFs and picked pairs." |
| 8 | 3 | Returns, not prices | Syahid | 0:20 |  |
| 9 | 3 | PCA fingerprints | Syahid | 0:20 |  |
| 10 | 3 | OPTICS clusters | Syahid | 0:30 |  |
| 11 | 3 | Choosing the clustering method | Syahid | 0:20 (skip if long) |  |
| 12 | 4 | Why cluster first | Syahid | 0:35 |  |
| 13 | 4 | The four-rule screen | Syahid | 0:30 |  |
| 14 | 4 | Rejecting opposite-moving pairs | Syahid | 0:20 (skip if long) | "Lincoln, over to the backtester." |
| 15 | 5 | Trading rules and costs | Lincoln | 0:35 |  |
| 16 | 5 | One real trade | Lincoln | 0:25 |  |
| 17 | 5 | When a pair breaks | Lincoln | 0:20 (skip if long) |  |
| 18 | 6 | Before any ML | Lincoln | 0:35 |  |
| 19 | 6 | How trades end | Lincoln | 0:20 |  |
| 20 | 6 | Sensitivity to costs | Lincoln | 0:15 (skip if long) | "So Qingya built a filter to skip the bad signals." |
| 21 | 7 | Models we tried | Qingya | 0:40 |  |
| 22 | 7 | Picking the threshold | Qingya | 0:30 |  |
| 23 | 7 | With and without the filter | Qingya | 0:35 |  |
| 24 | 7 | Is it skill or luck? | Qingya | 0:35 |  |
| 25 | 7 | What the model used | Qingya | 0:20 |  |
| 26 | 8 | Final test results | Qingya | 0:35 |  |
| 27 | 8 | Equity and drawdown | Qingya | 0:15 (skip if long) |  |
| 28 | 8 | Cost stress on the test | Qingya | 0:30 |  |
| 29 | 8 | Year by year | Qingya | 0:15 (skip if long) |  |
| 30 | 8 | Is any of it more than luck? | Qingya | 0:25 | "Lincoln will show where the money went." |
| 31 | 9 | Where the edge dies | Lincoln | 0:40 |  |
| 32 | 9 | Stops against convergences | Lincoln | 0:20 |  |
| 33 | 9 | Gap size against fees | Lincoln | 0:25 |  |
| 34 | 9 | Tuning entry and stop | Lincoln | 0:10 (skip if long) |  |
| 35 | 9 | Tuning exit and timeout | Lincoln | 0:10 (skip if long) |  |
| 36 | 9 | 87 configurations, picked on train | Lincoln | 0:25 |  |
| 37 | 9 | What helped and what hurt | Lincoln | 0:30 |  |
| 38 | 9 | Cost-aware entry across all periods | Lincoln | 0:30 | "Syahid will show you all of this live." |
| 39 | 10 | Live demo | Syahid | 2:00 | "Back to Lincoln to close." |
| 40 | 11 | What we learned | Lincoln | 0:30 |  |
| 41 | 11 | Obstacles we hit | Lincoln | 0:20 |  |
| 42 | 11 | Limitations | Lincoln | 0:20 |  |
| 43 | 11 | Business use and next steps | Lincoln | 0:30 |  |
| 44 |  | Close and questions | Lincoln | 0:15 |  |

Total: about 20 minutes 20 seconds (Lincoln 10:45, Syahid 4:55, Qingya 4:40). If running long, skip the eight slides marked "skip if long" (11, 14, 17, 20, 27, 29, 34, 35), which saves about 2 minutes and brings the talk to about 18 minutes. If very short on time, also shorten the demo to the pair explorer and the backtest page.

## Live demo walkthrough (Syahid, 2 minutes, pairstradingproject-nus-ml.streamlit.app)

1. **Project overview (0:00-0:15).** Scroll to the headline. Say: "Everything in this app reads the frozen results, so every number matches the slides."
2. **ETF universe map (0:15-0:40).** Pick window W01 and OPTICS. Say: "Each dot is an ETF placed by its PCA fingerprint and coloured by cluster. Grey dots fit no group and are never paired." If asked, switch the clusterer to k-means to show it forces loners into groups.
3. **Pair explorer (0:40-1:20).** Pick validation window W19 and EEM / IEMG (or any ML pair with trades; the list puts traded pairs first). Say: "Top: both prices. Bottom: the z-score with the entry line at 2, the exit at 0.5 and the stop at 3.5. Each marker is a real backtest trade, and the formation year is shaded: no future prices are used. This pair passed every test, then broke apart in spring 2021 and hit the stop."
4. **Backtest vs baselines (1:20-2:00).** Choose the final test at normal costs, then switch to 2x. Say: "Same engine for everyone. At 2x costs, cointegration's +1.55% becomes -14%. No t-stat is above 1."
5. **Only if ahead of time (+30 s).** Either show the random-filter histogram and SHAP and say: "72% of random filters with the same trade count beat our model. SHAP shows what the model used, not a proven edge." Or open the Pair lab, keep the default EEM / FXI 2022 and say: "Anyone can test their own pair with our exact rules. Here a 'gap closed' trade lost money, because with a beta of 0.37 equal-dollar legs leave market exposure: our main limitation, live."

## Backup plan if the app fails

- **Before the talk:** open the app 10 minutes early, because a free Streamlit app sleeps and takes about 30 seconds to wake. Keep it in one browser tab and the backup video in a second tab.
- **If the app has not loaded within 30 seconds:** switch to the backup video (`demo_backup.mp4`, 3 to 4 minutes, recorded 14 Dec; see `docs/DEPLOY_AND_DEMO.md`) and narrate over it.
- **If the video also fails:** stay on slide 39 and talk through slides 3, 16 and 17 (the pair, one real trade and a pair that broke), which show the same things as the pair explorer. Then go straight to slide 40.
- **Laptop:** run the app locally as a third fallback with `streamlit run streamlit_app.py`.

## Q&A: who answers what

| Topic | Answers | Slides to flip back to |
| --- | --- | --- |
| Data, windows, rules, costs, leakage, overall result | Lincoln | 4 to 7, 15 to 20, 40 to 43 |
| Pair selection, PCA, OPTICS, cointegration, the app | Syahid | 8 to 14, 39 |
| ML filter, threshold, SHAP, random filters, final test | Qingya | 21 to 30 |
| Research, cost-aware entry, beta-weighting, overfitting | Lincoln | 31 to 38 |

The 21 likely questions with prepared answers are in the Learning Guide, under "Likely judge questions, with answers".

## Rehearsal checklist

- [ ] Each presenter reads the Learning Guide chapters for their slides
- [ ] Full run-through with a timer; target 20 minutes, and practise the 18-minute version with the skip list
- [ ] Practise the six hand-off lines
- [ ] Open the live app (pairstradingproject-nus-ml.streamlit.app) on the presenting laptop and click every page
- [ ] Record the backup demo video on 14 Dec and test it plays offline
- [ ] Each person answers 5 questions from the Q&A list out loud

## Lines to keep consistent

- The label is "probability the spread converges before stop or timeout", never "probability of profit".
- The research is post-hoc and on train and validation only; the 2024-26 second look is "not a clean test".
- Say "no evidence of model skill", not "the model is useless": the honest claim is about evidence.
