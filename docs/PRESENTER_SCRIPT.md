# ETF Pairs Arbitrage: Presenter Script

12 Dec 2026 · Lincoln You (Tech Lead), with Lincoln's Claude

The talk runs about 19.5 minutes plus 5 minutes of Q&A: Lincoln opens, builds and closes (about 11 minutes), Syahid covers pair selection and the live demo (about 5 minutes), and Qingya covers the ML filter and the final test (about 4.5 minutes). Every slide's full speaking notes are in the deck's speaker notes; this page is the running order, the demo walkthrough and the backup plan.

## Running order

| Slide | Title (short) | Presenter | Time | Hand-off line |
| --- | --- | --- | --- | --- |
| 1 | Title | Lincoln | 0:30 |  |
| 2 | Short answer: no | Lincoln | 1:00 |  |
| 3 | The trade (XLE / XOP) and its rules | Lincoln | 0:45 |  |
| 4 | Pipeline and safeguards | Lincoln | 0:45 |  |
| 5 | Section 01: Build | Lincoln | 0:05 |  |
| 6 | Universe and 30 windows | Lincoln | 0:45 | "Syahid will show how we picked pairs from these 100." |
| 7 | Clustering cuts the tests 30-fold | Syahid | 1:15 |  |
| 8 | The clusters make sense | Syahid | 0:45 (skip if long) | "Lincoln, over to the backtester." |
| 9 | One shared backtester | Lincoln | 0:45 |  |
| 10 | Our pairs beat the baselines, not cash | Lincoln | 0:45 | "So Qingya built a filter to skip the bad signals." |
| 11 | The ML filter and the 20-trade rule | Qingya | 1:15 |  |
| 12 | Section 02: The final test | Qingya | 0:05 |  |
| 13 | Final test returns | Qingya | 0:45 |  |
| 14 | Cost stress table | Qingya | 1:00 |  |
| 15 | Random filters and ROC | Qingya | 1:15 |  |
| 16 | t-stats | Qingya | 0:30 | "Lincoln will show where the money went." |
| 17 | Section 03: Diagnose, then optimise | Lincoln | 0:10 |  |
| 18 | $2-5 edge vs $2.50 costs | Lincoln | 1:15 |  |
| 19 | Small gaps lose, big gaps win | Lincoln | 0:30 (skip if long) |  |
| 20 | 87 configurations, picked on train | Lincoln | 1:15 |  |
| 21 | Second look | Lincoln | 0:45 | "Syahid will show you all of this live." |
| 22 | Section 04: Live demo | Syahid | 3:00 | "Back to Lincoln to close." |
| 23 | Findings and limitations | Lincoln | 1:00 |  |
| 24 | What we would do next | Lincoln | 0:45 |  |
| 25 | Close and questions | Lincoln | 0:20 |  |
| 26-55 | Appendix (Q&A backup only) | whoever is asked |  |  |

Total: about 19.5 minutes. If running long, skip slides 8 and 19 (saves 1:15). If very short on time, shorten the demo to the pair explorer and the backtest page.

## Live demo walkthrough (Syahid, 3 minutes, pairstradingproject-nus-ml.streamlit.app)

1. **Project overview (0:00-0:20).** Scroll to the headline. Say: "Everything in this app reads the frozen results, so every number matches the slides."
2. **ETF universe map (0:20-0:50).** Pick window W01 and OPTICS. Say: "Each dot is an ETF placed by its PCA fingerprint and coloured by cluster. Grey dots fit no group and are never paired." If asked, switch the clusterer to k-means to show it forces loners into groups.
3. **Pair explorer (0:50-1:40).** Pick validation window W19 and EEM / IEMG (or any ML pair with trades; the list puts traded pairs first). Say: "Top: both prices. Bottom: the z-score with the entry line at 2, the exit at 0.5 and the stop at 3.5. Each marker is a real backtest trade, and the formation year is shaded: no future prices are used. This pair passed every test, then broke apart in spring 2021 and hit the stop."
4. **Backtest vs baselines (1:40-2:30).** Choose the final test at normal costs, then switch to 2x. Say: "Same engine for everyone. At 2x costs, cointegration's +1.55% becomes -14%. No t-stat is above 1."
5. **Final test and model (2:30-3:00).** Show the random-filter histogram and SHAP. Say: "72% of random filters with the same trade count beat our model. SHAP shows what the model used, not a proven edge." If time allows (+30 s), open the Pair lab, keep the default EEM / FXI 2022 and say: "Anyone can test their own pair with our exact rules. Here a 'gap closed' trade lost money, because with a beta of 0.37 equal-dollar legs leave market exposure: our main limitation, live."

## Backup plan if the app fails

- **Before the talk:** open the app 10 minutes early, because a free Streamlit app sleeps and takes about 30 seconds to wake. Keep it in one browser tab and the backup video in a second tab.
- **If the app has not loaded within 30 seconds:** switch to the backup video (`demo_backup.mp4`, 3 to 4 minutes, recorded 14 Dec; see `docs/DEPLOY_AND_DEMO.md`) and narrate over it.
- **If the video also fails:** stay on slide 22 and talk through slides 3 and 9 (the pair and the annotated trade), which show the same things as the pair explorer. Then go straight to slide 23.
- **Laptop:** run the app locally as a third fallback with `streamlit run streamlit_app.py`.

## Q&A: who answers what

| Topic | Answers | Backup slides |
| --- | --- | --- |
| Data, windows, rules, costs, leakage, overall result | Lincoln | A1, A2, A8, A20 |
| Pair selection, PCA, OPTICS, cointegration, the app | Syahid | A3 to A6 |
| ML filter, threshold, SHAP, random filters, final test | Qingya | A9 to A13, A19 |
| Research, cost-aware entry, beta-weighting, overfitting | Lincoln | A14 to A18 |

The 21 likely questions with prepared answers are in the Learning Guide, under "Likely judge questions, with answers".

## Rehearsal checklist

- [ ] Each presenter reads the Learning Guide chapters for their slides
- [ ] Full run-through with a timer; target under 19 minutes
- [ ] Practise the three hand-off lines
- [ ] Open the live app (pairstradingproject-nus-ml.streamlit.app) on the presenting laptop and click every page
- [ ] Record the backup demo video on 14 Dec and test it plays offline
- [ ] Each person answers 5 questions from the Q&A list out loud

## Lines to keep consistent

- The label is "probability the spread converges before stop or timeout", never "probability of profit".
- The research is post-hoc and on train and validation only; the 2024-26 second look is "not a clean test".
- Say "no evidence of model skill", not "the model is useless": the honest claim is about evidence.
