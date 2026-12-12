// Builds the presentation deck from the saved charts and numbers.
// Run from the repo root, after `python -m scripts.presentation_figures`:
//   npm install pptxgenjs   (once, anywhere on NODE_PATH)
//   node docs/slides/build_deck.js
// Output: docs/slides/ETF_Pairs_Arbitrage_Presentation.pptx
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const FIG = path.join(ROOT, "docs", "figures", "guide");
const DATA = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));
const OUT = path.join(__dirname, "ETF_Pairs_Arbitrage_Presentation.pptx");

const THEME = {
  name: "Pairs Arbitrage",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "1F5FBF", accent2: "E08A1E", accent3: "2E8B57", accent4: "C0392B",
    accent5: "8C6BB1", accent6: "7F7F7F", hlink: "1F5FBF", folHlink: "8C6BB1",
  },
};
const HEX = { navy: "14213D", ice: "EEF2F7", blue: "1F5FBF", lightBlue: "8FB3E8", orange: "E08A1E", green: "2E8B57",
  red: "C0392B", purple: "8C6BB1", grey: "9E9E9E", dark: "333333", mid: "666666", grid: "E5E5E5" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "ML-Assisted Statistical ETF Pairs Arbitrage";
pres.author = "Lincoln You, He Qingya, Muhammad Syahid";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.6;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "DARK_TITLE",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.0, w: W - 2 * M, h: 1.6, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.8, w: W - 2 * M, h: 2.2, fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.4, w: W - 2 * M, h: 1.2, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.75, w: W - 2 * M, h: 1.6, fontSize: 18, color: C.background2, valign: "top" }, text: "" } },
  ],
  slideNumber: { x: W - 1.0, y: H - 0.45, w: 0.6, h: 0.3, fontSize: 10, color: C.background2 },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.95, fontSize: 28, bold: true, color: C.text2, valign: "middle", align: "left" }, text: "" } },
    { text: { text: "NUS Fintech Society · ML-Assisted ETF Pairs Arbitrage", options: { x: M, y: H - 0.45, w: 7, h: 0.3, fontSize: 10, color: "7F7F7F" } } },
  ],
  slideNumber: { x: W - 1.0, y: H - 0.45, w: 0.6, h: 0.3, fontSize: 10, color: "7F7F7F" },
});

// ------------------------------------------------------------------ helpers
function fit(name, x, y, w, h) {
  const [pw, ph] = DATA.img[name];
  const r = Math.min(w / pw, h / ph);
  const iw = pw * r, ih = ph * r;
  return { path: path.join(FIG, name + ".png"), x: x + (w - iw) / 2, y, w: iw, h: ih, altText: name.replace(/_/g, " ") };
}
function content(section, title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function bullets(s, items, x, y, w, h, size = 16) {
  s.addText(items.map((t, i) => {
    const runs = typeof t === "string" ? { text: t } : t;
    return { text: runs.text, options: { bullet: true, breakLine: i < items.length - 1, bold: runs.bold || false, color: runs.color || HEX.dark } };
  }), { x, y, w, h, fontSize: size, valign: "top", paraSpaceAfter: 10, isTextBox: true, objectName: "commentary" });
}
function presenterTag(s, who) {
  s.addText(who, { x: W - 3.6, y: H - 0.45, w: 2.5, h: 0.3, fontSize: 10, color: "7F7F7F", align: "right", isTextBox: true, objectName: "presenter" });
}
// chart image on the left, commentary on the right
function chartSlide(section, title, img, items, who, notes, opts = {}) {
  const s = content(section, title, notes);
  const iw = opts.imgW || 8.3;
  s.addImage(fit(img, M, 1.45, iw, 5.4));
  bullets(s, items, M + iw + 0.35, 1.6, W - 2 * M - iw - 0.35, 5.2, opts.size || 15);
  presenterTag(s, who);
  return s;
}
// full-width image with a takeaway line underneath
function wideSlide(section, title, img, takeaway, who, notes) {
  const s = content(section, title, notes);
  s.addImage(fit(img, M, 1.4, W - 2 * M, takeaway ? 4.95 : 5.5));
  if (takeaway) s.addText(takeaway, { x: M, y: 6.45, w: W - 2 * M, h: 0.5, fontSize: 15, italic: true, color: HEX.navy, isTextBox: true, objectName: "takeaway" });
  if (who) presenterTag(s, who);
  return s;
}
function stat(s, x, y, w, big, label, colour) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.55, fill: { color: HEX.ice }, line: { color: HEX.ice }, rectRadius: 0.12, objectName: "stat card" });
  s.addText(big, { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: 0.85, fontSize: 36, bold: true, color: colour || HEX.navy, fontFace: "Cambria", isTextBox: true, margin: 0 });
  s.addText(label, { x: x + 0.2, y: y + 0.92, w: w - 0.4, h: 0.55, fontSize: 12, color: HEX.dark, isTextBox: true, margin: 0, valign: "top" });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: "444444", valAxisLabelColor: "444444", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  dataLabelFontSize: 11, dataLabelColor: "333333", valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" } };
const T = DATA.test;

// ================================================================== 1. opening
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Opening" });
s.addText("ML-Assisted Statistical ETF Pairs Arbitrage", { placeholder: "title" });
s.addText([
  { text: "Can machine learning pick which pairs trades are worth taking, after costs?", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Lincoln You (Tech Lead) · He Qingya · Muhammad Syahid", options: { breakLine: true } },
  { text: "NUS Fintech Society ML/AI Capstone · December 2026" },
], { placeholder: "body" });
s.addNotes("LINCOLN (30 s). Good afternoon. We built a full statistical-arbitrage system on 100 US ETFs and asked one question: can machine learning pick which pairs trades are worth taking once you pay realistic costs? I'll give you the answer on the next slide, then show you how we got there, why it came out the way it did, and what we would do next. Qingya and Syahid will take you through the parts they owned.");

s = content("Opening", "The answer up front: a careful build, an honest negative result, and a clear diagnosis",
  "LINCOLN (1 min). Lead with the answer. Our frozen ML strategy lost 1.68% in the one final test, 2024 to December 2026, while cash made zero. Random filters that took the same number of trades did better 72% of the time, so the model showed no skill. No strategy in any period has a t-stat significantly above zero. But we know exactly why: our pairs earn about 2 to 5 dollars a trade before costs and costs take about 2.50. The rest of the talk is how we built it, how we tested it without fooling ourselves, and what that diagnosis tells us to do next.");
s.addChart(pres.charts.BAR, [{ name: "Final test return, 1x costs (%)", labels: ["Cointegration only", "Cash", "200 random filters (avg)", "ML filter (ours)", "Distance (textbook)", "Our pairs, no filter"],
  values: [T.coint[0], 0, DATA.random_test, T.ml_filtered[0], T.distance[0], T.ml_nofilter[0]] }], {
  x: M, y: 1.45, w: 7.4, h: 5.3, barDir: "bar", chartColors: [HEX.blue], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00\"%\"",
  valAxisLabelFormatCode: "0\"%\"", showLegend: false, showTitle: true, title: "Final test, 2024 to 4 Dec 2026, total return at 1x costs", titleFontSize: 14, titleColor: HEX.navy,
  catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -9, valAxisMaxVal: 3, ...chartText, objectName: "final test chart" });
stat(s, 8.4, 1.55, 4.3, "-1.68%", "ML filter in the one final test (Sharpe -0.51, 31 trades); cash made 0%", HEX.red);
stat(s, 8.4, 3.3, 4.3, "72%", "of 200 count-matched random filters beat the model; test ROC-AUC 0.51", HEX.navy);
stat(s, 8.4, 5.05, 4.3, "$2-5 vs $2.50", "edge per trade before costs, against fees + borrow per trade", HEX.navy);
presenterTag(s, "Lincoln");

s = content("Opening", "The bet: when two ETFs that move together drift apart, buy the laggard and short the leader",
  "LINCOLN (45 s). XLE and XOP are two oil ETFs. In the formation year, shaded grey, we fit the line between their log prices and measure the normal size of the gap. In the trading half we only watch the z-score of that gap: past plus or minus 2 we enter, buying the cheap one and shorting the rich one with 1,000 dollars each; at 0.5 the gap has closed and we exit; at 3.5 we stop out; after 20 days we time out. Being long one and short the other cancels most market moves, so the profit comes from the gap closing.");
s.addImage(fit("02_example_pair_XLE_XOP", M, 1.4, 8.6, 5.5));
bullets(s, [
  { text: "Formation (12 months): fit alpha and beta on log prices, freeze the gap's mean and spread", bold: false },
  "Trading (6 months): enter at |z| > 2, exit at 0.5, stop at 3.5, time out after 20 days",
  "USD 1,000 long + USD 1,000 short: market-neutral by design (correlation with SPY about 0)",
  "Signal at the close, trade at the next open",
], M + 8.9, 1.6, W - 2 * M - 8.9, 5.2, 15);
presenterTag(s, "Lincoln");

s = content("Opening", "One pipeline, one frozen dataset, one rulebook: every phase builds on the saved output of the last",
  "LINCOLN (45 s). This is the whole system. Data was downloaded once and frozen, so all three of us worked from identical numbers. Every number in the seven trading rules lives in one config file. Pair selection, the backtester, the ML filter and the final test each read the previous phase's saved output. The final test ran exactly once. After it, we did post-hoc research on train and validation years only. Each step had a reviewed checkpoint, and every decision is logged in our decision diary.");
s.addImage(fit("00_pipeline", M, 1.5, W - 2 * M, 2.9));
const disc = [["Frozen data", "100 ETFs, 2011 to 4 Dec 2026, downloaded once"], ["Rules first", "7 locked rules in one config file, set before results"],
  ["Test once", "2024 to Dec 2026 sealed until the final run"], ["Leak-proofed", "7 automatic leakage tests run with every change"]];
disc.forEach(([h, b], i) => {
  const x = M + i * 3.07;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.75, w: 2.85, h: 1.85, fill: { color: HEX.ice }, line: { color: HEX.ice }, rectRadius: 0.12, objectName: "discipline card" });
  s.addText(h, { x: x + 0.2, y: 4.9, w: 2.45, h: 0.5, fontSize: 18, bold: true, color: HEX.navy, fontFace: "Cambria", isTextBox: true, margin: 0 });
  s.addText(b, { x: x + 0.2, y: 5.45, w: 2.45, h: 1.0, fontSize: 14, color: HEX.dark, isTextBox: true, margin: 0, valign: "top" });
});
presenterTag(s, "Lincoln");

// ================================================================== 2. build
pres.addSection({ title: "1. Build" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "1. Build" });
s.addText("1. Build", { placeholder: "title" });
s.addText("Universe, pair selection, backtester and the ML trade filter", { placeholder: "body" });
s.addNotes("LINCOLN (5 s). First, how we built it.");

chartSlide("1. Build", "100 liquid US ETFs across five groups, cut into 30 rolling windows: learn 12 months, trade 6",
  "01_windows", [
    "34 sector, 26 country, 16 broad, 14 bond, 10 commodity ETFs; adjusted prices plus VIX",
    "18 train windows (2012-20), 6 validation (2021-23), 6 test (2024 to Dec 2026)",
    "Pairs are re-picked every 6 months, because relationships change",
    "Near-twins (SPY/IVV/VOO) kept on purpose; closed funds excluded, a survivorship bias we disclose",
  ], "Lincoln",
  "LINCOLN (45 s). The universe is 100 liquid ETFs in five groups. History is cut into 30 rolling windows: 12 months to fit pairs, 6 months to trade them with everything locked, then roll forward 6 months. 18 windows train, 6 validate, 6 are the sealed test. We kept same-index twins like SPY and IVV deliberately because they show why naive pair methods fail, and we disclose that closed funds are missing.");

chartSlide("1. Build", "Clustering first cuts the tests 30-fold, so far fewer fluke pairs reach the cointegration screen",
  "02_selection_funnel", [
    "Testing all ~4,836 pairs at p < 0.05 lets ~240 pass by luck each window",
    "PCA (5 components, 77% of variance) gives each ETF a fingerprint; OPTICS groups look-alikes and leaves loners out",
    "4-rule screen inside clusters: Engle-Granger p < 0.05, half-life 1-60 days, 12+ mean crossings, beta > 0",
    "Result: ~15 pairs per window, 83% from the same ETF group (27% without clustering)",
  ], "Syahid",
  "SYAHID (1 min 15 s). The core problem in pair selection is multiple testing. With 100 ETFs there are about 4,800 possible pairs. Test them all at a 5% bar and about 240 pass by luck, like long-term bonds against oil drillers. So we cluster first. PCA turns each ETF's daily returns into a five-number fingerprint, and OPTICS groups ETFs with similar fingerprints while leaving loners out. Only pairs inside a cluster are tested, about 158 a window instead of 4,800. Then a strict four-rule screen keeps about 15. We added the positive-beta rule ourselves after finding that one in five cointegration-only pairs moved in opposite directions, which is a doubled market bet, not a hedge. That rule made returns slightly worse, and we kept it anyway because it makes the strategy what it claims to be.");

chartSlide("1. Build", "The clusters are economically sensible: bonds, energy, precious metals and banks group together",
  "02_cluster_map_W01", [
    "OPTICS beat DBSCAN and k-means: tightest groups (silhouette 0.58 vs 0.56 and 0.45) and fewest tests (158 vs 542 and 641)",
    "Settings chosen on training windows only: 5 to 10 components give 14-17 pairs a window, so we took the simplest",
    "Honest finding: the pass rate inside clusters (9.4%) is barely above all pairs (8.2%); clustering's value is removing nonsense candidates",
  ], "Syahid",
  "SYAHID (45 s, skip if running long). This is the first window's map. Each dot is an ETF placed by its fingerprint and coloured by cluster. You can see what a human would draw: the bond funds, the energy funds, gold and silver, US banks. Grey ETFs fit no group and are never paired. We compared OPTICS with DBSCAN and k-means and chose it on training windows only. One honest finding: clustering doesn't make the cointegration test easier to pass; its value is in throwing out nonsense candidates before we test.", { imgW: 8.6, size: 14 });

chartSlide("1. Build", "One shared backtester replays every trade under the same rules and realistic costs",
  "03_annotated_trade", [
    "Every strategy runs through the same engine, so differences come from the strategy, not the code",
    "Costs: 0.05% per leg per trade + 1% a year borrow on the short; stress-tested at 2x and 4x",
    "10 slots of USD 1,000 each side; max 2 positions per ETF; a stopped pair is blocked for the window",
    "Hand-checked trades in the tests; test years locked behind a flag",
  ], "Lincoln",
  "LINCOLN (45 s). Here is one real trade. The signal fires at the close when z crosses 2, we enter at the next open, the gap closes eight days later, and we exit at the next open. Gross 19 dollars, about 2.30 in fees and borrow, net 17. Every strategy, ours and the baselines, goes through this one engine with the same costs, and the test years were locked behind a flag until the final run.");

chartSlide("1. Build", "Better pairs beat the textbook baselines, but on validation nothing beat cash after costs",
  "03_equity_train_val", [
    { text: "Train 2012-20: our pairs +3.4% (Sharpe 0.20); cointegration only -10.7%; distance -19.6%" },
    { text: "Validation 2021-23: our pairs -1.0%; cointegration only -22.8%; distance -3.9%; cash 0%" },
    "Distance picks near-twins whose gaps are smaller than the fees; kept textbook as a fair yardstick",
    { text: "Only 1 in 4 trades converge and 31% stop: the gap the ML filter had to close", bold: true, color: HEX.navy },
  ], "Lincoln",
  "LINCOLN (45 s). Before any machine learning, our cluster-based pairs clearly beat both classic baselines, with far smaller drawdowns. But on validation even ours lost 1%, and nothing beat cash. Only one trade in four converged and almost a third hit the stop. That set the job for the ML filter: skip the signals that won't converge. Note that we left the distance baseline exactly as the textbook describes; quietly improving the method you're trying to beat would make the comparison dishonest.");

chartSlide("1. Build", "The ML filter: XGBoost picked on validation Sharpe, guarded by a 20-trade minimum set in advance",
  "04_threshold_sweep", [
    "Label: does the gap converge before the stop or timeout? 10 features known at the signal close",
    "Logistic regression (3 settings) and XGBoost (depth 2, 3), trained on 2012-20; thresholds 0.3-0.8 on 2021-23",
    "Without the 20-trade minimum the 'best' model made 4 trades; we kept the rule because it predated the results",
    "Chosen: XGBoost depth 3 at 0.30: +0.70%, Sharpe 0.22, 27 trades on validation",
  ], "Qingya",
  "QINGYA (1 min 15 s). For each signal I built ten features using only data up to that day's close, such as the z-score, half-life, correlation, VIX and days into the window, and the label of whether the gap converged before a stop or timeout. I trained logistic regression and XGBoost on 2012 to 2020 and chose the model and threshold by after-cost Sharpe on 2021 to 2023. A rule from before any results said a choice needs at least 20 validation trades. Without it, the winner would have been a model with four trades, which is luck, not evidence. We kept the rule. The chosen XGBoost made plus 0.70% on validation with 27 trades. Then we froze the config, the model, the threshold and the features before the test.");

// ================================================================== 3. weak alpha
pres.addSection({ title: "2. Weak alpha" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "2. Weak alpha" });
s.addText("2. The final test: weak alpha", { placeholder: "title" });
s.addText("Frozen system, run once on 2024 to 4 Dec 2026", { placeholder: "body" });
s.addNotes("QINGYA (5 s). Then we opened the sealed test, once.");

s = content("2. Weak alpha", "The frozen filter lost 1.68% in the final test, and every strategy collapses when costs double",
  "QINGYA (1 min 15 s). This is the one final test, run once with the frozen model. At normal costs our filter lost 1.68%, cash made zero, and cointegration-only made plus 1.55%. But look what happens when costs double: cointegration-only falls to minus 14%, because it trades 650 times on mostly fluke pairs. Our filter is the least cost-sensitive because it trades only 31 times, but it is still negative. We did not retrain or retune after seeing this. The validation result was used to choose the model, so only this test counts.");
s.addChart(pres.charts.BAR, [
  { name: "1x costs", labels: ["ML filter (ours)", "Cointegration only", "Our pairs, no filter", "Distance"], values: [T.ml_filtered[0], T.coint[0], T.ml_nofilter[0], T.distance[0]] },
  { name: "2x costs", labels: ["ML filter (ours)", "Cointegration only", "Our pairs, no filter", "Distance"], values: [T.ml_filtered[1], T.coint[1], T.ml_nofilter[1], T.distance[1]] },
  { name: "4x costs", labels: ["ML filter (ours)", "Cointegration only", "Our pairs, no filter", "Distance"], values: [T.ml_filtered[2], T.coint[2], T.ml_nofilter[2], T.distance[2]] },
], { x: M, y: 1.45, w: 8.3, h: 5.35, barDir: "col", barGrouping: "clustered", chartColors: [HEX.navy, HEX.blue, HEX.lightBlue],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "b",
  showTitle: true, title: "Final test total return by cost level", titleFontSize: 14, titleColor: HEX.navy, ...chartText, dataLabelFontSize: 10, objectName: "cost stress chart" });
bullets(s, [
  { text: "Cash 0%. Cointegration only +1.55% at 1x, but -14.4% at 2x and -46.2% at 4x" },
  { text: "ML filter -1.68%, Sharpe -0.51, max drawdown -3.0%, 31 trades (8 converged, 13 stopped, 10 timed out)" },
  "Smaller loss than our unfiltered pairs (-7.43%), but with 31 trades against 167",
  { text: "No retraining or retuning after the result; the test is spent", bold: true, color: HEX.navy },
], M + 8.65, 1.6, W - 2 * M - 8.65, 5.2, 15);
presenterTag(s, "Qingya");

s = content("2. Weak alpha", "Is it skill? No: random filters with the same trade count did better, and AUC fell to a coin flip",
  "QINGYA (1 min 15 s). The filter lost less than trading every signal, so is that skill? The fair comparison is a random filter that takes the same number of trades. I ran 200 of them through the same backtester. On validation they matched the model; on the test, 72% beat it. The ROC curves tell the same story: 0.88 on the training years, 0.58 on validation, 0.51 on the test, a coin flip. The model memorised noise in the training years. So the honest conclusion is that trading less helped, not the model's ranking.");
s.addImage(fit("04_random_filters", M, 1.45, 7.9, 3.0));
s.addImage(fit("04_roc_curves", M + 8.2, 1.4, W - 2 * M - 8.2, 3.9));
bullets(s, [
  "Validation: random filters averaged +0.66% vs the model's +0.70%; 48% beat it",
  "Test: random filters averaged -0.80% vs the model's -1.68%; 72% beat it",
  "ROC-AUC 0.88 (train) to 0.58 (validation) to 0.51 (test): overfitting",
], M, 4.75, 7.9, 2.0, 15);
s.addText("Top SHAP features: days since window start, spread std, 60-day correlation, half-life: influence, not a proven edge", { x: M + 8.2, y: 5.4, w: W - 2 * M - 8.2, h: 1.3, fontSize: 13, italic: true, color: HEX.mid, isTextBox: true });
presenterTag(s, "Qingya");

chartSlide("2. Weak alpha", "Is it luck? No strategy's return is significantly above zero in any period",
  "05_t_stats", [
    "Newey-West t-stats allow for linked days (one trade lasts up to 20 days)",
    "Largest t anywhere: 0.62 (our pairs, train). Our filter on test: t = -0.90, p = 0.37",
    "Distance is significantly negative everywhere (test t = -7.6): fees on near-twins",
    "Rule of thumb: t ≈ Sharpe × √years, so 3 test years need a Sharpe above 1.1 to clear 2",
  ], "Qingya",
  "QINGYA (30 s). Sharpe tells you how good a return is; the t-stat tells you whether to trust it. We used Newey-West because one trade spans up to 20 days, so neighbouring days are linked. Nothing is significantly above zero anywhere. The only significant result is negative: distance, which pays fees on near-twins. So we are not hiding a winner; there isn't one.");

// ================================================================== 4. diagnose and optimise
pres.addSection({ title: "3. Diagnose and optimise" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "3. Diagnose and optimise" });
s.addText("3. Diagnose, then optimise", { placeholder: "title" });
s.addText("Where does the money go, and which fix survives our own checks? Train and validation years only", { placeholder: "body" });
s.addNotes("LINCOLN (10 s). Before trying to fix anything, we asked where the money goes. All of this research used only train and validation years and changed nothing in the official results.");

const D = DATA.diag;
const dlab = ["Ours, train", "Ours, val", "Coint, train", "Coint, val", "Distance, train", "Distance, val"];
const dk = ["ml_train", "ml_val", "coint_train", "coint_val", "distance_train", "distance_val"];
s = content("3. Diagnose and optimise", "Where the edge dies: our pairs earn $2-5 a trade before costs, and costs take about $2.50",
  "LINCOLN (1 min 15 s). We replayed every signal from 2012 to 2023 on its own and split each trade into gross profit, fees and borrow. Our cluster pairs do have an edge: about 2 dollars a trade in training and 5 in validation, before costs. The baselines have essentially none. But costs take about 2.50 a trade, so the edge and the fees are the same size and the fees decide the sign. That is why the 2x cost test hurts so much. The problem is not mainly the ML filter; most gaps are simply too small to pay for the trade.");
s.addChart(pres.charts.BAR, [
  { name: "Gross profit before costs", labels: dlab, values: dk.map(k => D[k][0]) },
  { name: "Fees + borrow", labels: dlab, values: dk.map(k => D[k][1]) },
  { name: "Net profit", labels: dlab, values: dk.map(k => D[k][2]) },
], { x: M, y: 1.45, w: 8.3, h: 5.35, barDir: "col", barGrouping: "clustered", chartColors: ["8FB3E8", "BDBDBD", HEX.navy],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", valAxisLabelFormatCode: "\"$\"0", showLegend: true, legendPos: "b",
  showTitle: true, title: "USD per trade on USD 1,000 legs, every 2012-23 signal replayed alone", titleFontSize: 14, titleColor: HEX.navy, ...chartText, dataLabelFontSize: 9, objectName: "gross vs net chart" });
bullets(s, [
  "Our pairs: +$1.87 / +$5.18 gross (train / val), the only real pre-cost edge",
  "Baselines: about $0 gross, so pure fees",
  "A third of signals stop (about -$14 each), a quarter converge (+$15 to +$26)",
  "Only 2.4 to 2.7 of 10 slots in use on average: most capital idle",
], M + 8.65, 1.6, W - 2 * M - 8.65, 5.2, 15);
presenterTag(s, "Lincoln");

chartSlide("3. Diagnose and optimise", "The pattern that holds in both periods: small gaps lose, gaps over 10x the fee make money",
  "06_net_by_gap", [
    "Expected gap = dollars made if the spread fully closes, compared with the $2 round-trip fee",
    "Under 5x the fee: -$1.6 to -$4.4 a trade, in both periods",
    "Over 10x the fee: +$0.2 to +$6.3 a trade, in both periods",
    { text: "Hypothesis: only trade gaps big enough to pay for themselves (cost-aware entry)", bold: true, color: HEX.navy },
  ], "Lincoln",
  "LINCOLN (30 s, skip if running long). Most slicing of the data flips sign between train and validation, which means it's noise. This one doesn't. Trades whose expected gap is less than five times the fee lose money in both periods; trades over ten times the fee make money in both. That gave us one clear hypothesis to test: cost-aware entry.");

chartSlide("3. Diagnose and optimise", "87 configurations, picked on train only: ideas that shine on train mostly land near zero later",
  "06_variants_train_vs_val", [
    "28 ideas + 55 grid cells, each on train and validation at 1x and 2x costs",
    "Pick rule fixed in advance: best train Sharpe, 150+ trades, profitable at 2x costs",
    "It picked cost-aware entry (gap ≥ 10x fee): validation -1.0% to -0.3%; at 2x costs -5.0% to -0.6%",
    "Textbook upgrades failed: beta-weighted legs -2.1%, Kalman hedge -3% to -11% on validation",
    { text: "Deflated Sharpe after 87 tries: 0.19 (convincing = 0.95)", bold: true, color: HEX.navy },
  ], "Lincoln",
  "LINCOLN (1 min 15 s). Then we optimised, carefully. 87 configurations, but chosen by a rule fixed in advance and using training years only, then checked on validation. Each grey dot is an idea. The ones that shine on train mostly land near zero on validation, which is what a weak edge plus overfitting looks like. The rule picked cost-aware entry, which helped in both periods and most at higher costs. The textbook upgrades, beta-weighted legs and a Kalman hedge ratio, made things worse: a one-year beta is noisy and the Kalman filter chases noise. Finally we deflated the Sharpe for having tried 87 things: 0.19, far from convincing.", { size: 14 });

s = content("3. Diagnose and optimise", "A labelled second look at 2024-26: cost-aware entry loses less, but still loses",
  "LINCOLN (45 s). We committed the pick to git and took one second look at the test years, clearly labelled as not a clean test because we had already seen them. Cost-aware entry lost 6.1% instead of 7.4%, and at double costs 5.3% instead of 11.6%. It loses less by skipping hopeless trades, but half its trades still hit the stop. So our recommendation was to change nothing in the official build, and to present this as future work to test on genuinely new data.");
s.addChart(pres.charts.BAR, [
  { name: "Frozen rules, our pairs (official)", labels: ["1x costs", "2x costs", "4x costs"], values: T.ml_nofilter.map(v => Math.round(v * 10) / 10) },
  { name: "Cost-aware entry, gap ≥ 10x fee", labels: ["1x costs", "2x costs", "4x costs"], values: DATA.second },
], { x: M, y: 1.45, w: 7.6, h: 5.35, barDir: "col", barGrouping: "clustered", chartColors: [HEX.lightBlue, HEX.navy], showValue: true,
  dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "b",
  showTitle: true, title: "2024 to 4 Dec 2026 total return (second look, not a clean test)", titleFontSize: 14, titleColor: HEX.navy, ...chartText, objectName: "second look chart" });
bullets(s, [
  "Pick committed to git before this ran; ran once",
  "Frozen rules reproduce the official -7.43% exactly",
  "58 of 113 trades still hit the stop: in 2024-26 the gaps kept widening",
  { text: "Decision: keep the official build frozen; cost-aware entry is the lead future work", bold: true, color: HEX.navy },
], M + 7.95, 1.6, W - 2 * M - 7.95, 5.2, 15);
presenterTag(s, "Lincoln");

// ================================================================== 5. demo, findings, future
pres.addSection({ title: "4. Demo and close" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "4. Demo and close" });
s.addText("Live demo", { placeholder: "title" });
s.addText([
  { text: "pairstradingproject-nus-ml.streamlit.app", options: { breakLine: true, bold: true } },
  { text: "Overview → ETF universe map → Pair explorer → Backtest vs baselines → Final test and model → Pair lab", options: { breakLine: true } },
  { text: "Results pages read frozen files only, so every number matches this deck; the Pair lab lets anyone test their own pair with our rules" },
], { placeholder: "body" });
s.addNotes("SYAHID (3 min). Open the app (wake it 10 minutes early). 1) Overview: point at the headline. 2) ETF universe map: window W01, OPTICS; grey dots fit no group. 3) Pair explorer: validation window W19, EEM / IEMG; show the entry, exit and stop lines and the trade markers; it passed every test, then broke apart in spring 2021 and hit the stop. 4) Backtest vs baselines: final test, normal costs then 2x; cointegration's +1.55% becomes -14%. 5) Final test and model: random-filter histogram and SHAP. 6) If time allows, Pair lab with the default EEM / FXI 2022: a gap-closed trade lost money because a beta of 0.37 leaves market exposure with equal-dollar legs. If the app hasn't loaded in 30 seconds, switch to the backup video tab and keep talking. Full script: docs/PRESENTER_SCRIPT.md.");

s = content("4. Demo and close", "What we learned, and the limitations we disclose",
  "LINCOLN (1 min). Three findings. Clustering picks better pairs than the textbook methods, and those are the only pairs with a real edge before costs. That edge is about the size of the fees, so after costs nothing beats cash robustly. And the ML filter showed no skill, because it was asked the wrong question. On the right, the limitations we'd want you to know: survivorship bias, equal-dollar legs, validation reused for two choices, near-twin ETFs, small samples and a simple cost model. None of these would turn the result positive; most would make it worse.");
const finds = [
  ["Better pairs", "PCA + OPTICS beat distance and cointegration-only, and are the only pairs with a pre-cost edge"],
  ["Edge ≈ fees", "$2-5 a trade before costs vs $2.50 of costs; nothing beats cash robustly; no t-stat above 0.62"],
  ["No ML skill", "AUC 0.51 on test; random filters beat it 72% of the time; it predicted 'converges', not 'pays'"],
];
finds.forEach(([h, b], i) => {
  const y = 1.55 + i * 1.75;
  s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.1, w: 0.7, h: 0.7, fill: { color: HEX.navy }, line: { color: HEX.navy }, objectName: "finding marker" });
  s.addText(String(i + 1), { x: M, y: y + 0.1, w: 0.7, h: 0.7, fontSize: 20, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
  s.addText(h, { x: M + 0.95, y, w: 5.3, h: 0.5, fontSize: 20, bold: true, color: HEX.navy, fontFace: "Cambria", isTextBox: true, margin: 0 });
  s.addText(b, { x: M + 0.95, y: y + 0.5, w: 5.3, h: 1.0, fontSize: 15, color: HEX.dark, isTextBox: true, margin: 0, valign: "top" });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.2, y: 1.5, w: W - M - 7.2, h: 5.3, fill: { color: HEX.ice }, line: { color: HEX.ice }, rectRadius: 0.12, objectName: "limitations card" });
s.addText("Limitations", { x: 7.45, y: 1.65, w: 5, h: 0.5, fontSize: 20, bold: true, color: HEX.navy, fontFace: "Cambria", isTextBox: true, margin: 0 });
bullets(s, [
  "Survivorship bias: closed ETFs are missing",
  "Equal-dollar legs (beta-weighting tested: worse)",
  "Validation chose both model and threshold",
  "Near-twin ETFs weaken the distance baseline",
  "Small samples: 31 test trades; slots mostly idle",
  "Simple cost model; no bid-ask or hard-to-borrow fees",
], 7.45, 2.25, W - M - 7.45 - 0.25, 4.4, 15);
presenterTag(s, "Lincoln");

s = content("4. Demo and close", "What we would do next, in priority order",
  "LINCOLN (45 s). If we had three more months: first, combine cost-aware entry with an ML target of 'profitable after costs' and test it on genuinely new data, 2027 onward or paper trading. That target already ranked validation trades better, AUC 0.63 against 0.52, though not yet convincingly. Second, a bigger and less similar universe, to use more than two or three of our ten slots. Third, cheaper execution. We chose not to bolt any of this onto the submission, because it could only be checked on years we've already seen.");
const next = [
  ["1", "Cost-aware entry + a 'profitable after costs' ML target", "Validation AUC 0.63 vs 0.52 for the frozen model; test on 2027+ data or paper trading"],
  ["2", "More, and less similar, pairs", "A larger universe or single stocks: use more than 2-3 of the 10 slots and find bigger gaps"],
  ["3", "Cheaper execution", "Trade at the close, net opposite trades, cheaper instruments"],
  ["4", "Different-group pairs", "Positive in both periods but under 50 trades each: a lead, not a finding"],
];
next.forEach(([n, h, b], i) => {
  const y = 1.55 + i * 1.3;
  s.addShape(pres.shapes.OVAL, { x: M, y: y + 0.05, w: 0.65, h: 0.65, fill: { color: HEX.blue }, line: { color: HEX.blue }, objectName: "step marker" });
  s.addText(n, { x: M, y: y + 0.05, w: 0.65, h: 0.65, fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
  s.addText(h, { x: M + 0.9, y, w: 11, h: 0.45, fontSize: 19, bold: true, color: HEX.navy, isTextBox: true, margin: 0 });
  s.addText(b, { x: M + 0.9, y: y + 0.47, w: 11, h: 0.6, fontSize: 15, color: HEX.dark, isTextBox: true, margin: 0, valign: "top" });
});
presenterTag(s, "Lincoln");

s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "4. Demo and close" });
s.addText("Built carefully, tested once, explained honestly", { placeholder: "title" });
s.addText([
  { text: "Live app: pairstradingproject-nus-ml.streamlit.app", options: { breakLine: true } },
  { text: "Repo: github.com/ETF-Pair-Arbitrage-ML/PairsTradingProj", options: { breakLine: true } },
  { text: "Every chart rebuilds with: python -m scripts.presentation_figures", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Thank you. Questions?" },
], { placeholder: "body" });
s.addNotes("LINCOLN (20 s). To sum up: we built it carefully, tested it once, and can explain exactly why it doesn't beat cash and what would. Everything is in the repo and every chart rebuilds from saved files. Thank you; we're happy to take questions. (Q&A answers: docs/LEARNING_GUIDE.md, 'Likely judge questions'. Appendix slides follow for backup.)");

// ================================================================== appendix
pres.addSection({ title: "Appendix" });
s = pres.addSlide({ masterName: "SECTION", sectionTitle: "Appendix" });
s.addText("Appendix", { placeholder: "title" });
s.addText("Every other chart, for Q&A", { placeholder: "body" });
const appendix = [
  ["01_universe", "A1. The universe: 100 ETFs in five groups; 94 to 100 usable per window"],
  ["01_prices_vs_returns", "A2. Prices wander, returns move together: why PCA uses daily returns"],
  ["02_pca_variance", "A3. Five principal components explain 77% of daily movement on average"],
  ["02_clusterer_comparison", "A4. OPTICS vs DBSCAN vs k-means, average of 30 windows"],
  ["02_multiple_testing", "A5. Multiple testing: pairs that pass vs pairs expected to pass by luck"],
  ["02_beta_distribution", "A6. Testing every pair lets through opposite-moving 'pairs'; beta ≤ 0 is now rejected"],
  ["03_exit_reasons", "A7. How trades end, train and validation"],
  ["03_cost_stress_train_val", "A8. Train and validation returns at 1x, 2x and 4x costs"],
  ["04_label_balance", "A9. Label mix: only about 1 in 4 signals converge"],
  ["04_shap_importance", "A10. SHAP feature influence, validation and test"],
  ["A3_shap_distribution_test", "A11. SHAP values for every test signal"],
  ["05_test_equity_drawdown", "A12. Final test equity curves and drawdowns"],
  ["05_test_by_year", "A13. Final test by calendar year"],
  ["06_exits", "A14. Stops outnumber convergences and wipe out their gains"],
  ["06_grid_entry_stop", "A15. Entry x stop grid: the train-best cell fails on validation"],
  ["A1_grid_exit_timeout", "A16. Exit x timeout grid: no region is good in both periods"],
  ["A2_variants_sharpe_train_vs_val", "A17. All variant and grid runs by Sharpe, train vs validation"],
  ["06_research_summary", "A18. Cost-aware entry vs frozen rules in all three periods"],
  ["00_headline_final_test", "A19. Final test returns, including the random-filter average"],
  ["A7_phase6_pca_variance", "A20. Syahid's method figure: PCA variance explained per window"],
  ["A8_phase6_clusterer_comparison", "A21. Syahid's method figure: OPTICS vs DBSCAN vs k-means"],
  ["A9_phase6_example_pair", "A22. Syahid's method figure: EWH / MCHI in W14, one stop wipes out three convergences"],
].filter(([img]) => DATA.img[img]);
appendix.forEach(([img, title]) => wideSlide("Appendix", title, img, null, null, "Backup slide for Q&A. Source and plain-English explanation: docs/LEARNING_GUIDE.md."));

s = content("Appendix", `A${appendix.length + 1}. Leakage review: seven automatic checks, all passing`,
  "Backup for Q&A on look-ahead bias. Each check is a test in common/tests/test_leakage.py.");
const rows = [["#", "Could the future have leaked in?", "How we checked", "Result"],
  ["1", "Learn on the past, trade the future", "Formation ends before trading, windows never overlap", "Pass"],
  ["2", "Pair numbers from formation only", "120 pairs refitted on formation prices", "Identical to 8 dp"],
  ["3", "Act on a signal only the next day", "All 5,244 saved trades enter at the next open", "Pass"],
  ["4", "z from the frozen fit", "40 signal-day z-scores recomputed", "Pass"],
  ["5", "Features use only past data", "Scramble all prices after a date; earlier features unchanged", "Pass"],
  ["6", "Purge at the training cutoff", "1,013 training rows equal the purged set", "Pass (safe by design)"],
  ["7", "Model chosen without test years", "Model file hash matches the final-test manifest", "Pass"]];
s.addTable(rows.map((r, i) => r.map(c => ({ text: c, options: { bold: i === 0, color: i === 0 ? "FFFFFF" : HEX.dark, fill: { color: i === 0 ? HEX.navy : (i % 2 ? "FFFFFF" : HEX.ice) } } }))),
  { x: M, y: 1.5, w: W - 2 * M, colW: [0.5, 3.6, 5.6, 2.43], fontSize: 14, border: { type: "solid", pt: 0.5, color: "D9D9D9" }, rowH: 0.6, objectName: "leakage table" });

pres.writeFile({ fileName: OUT }).then(async () => {
  const theme = process.env.APPLY_THEME_JS;
  if (theme) {
    const { applyTheme } = require(theme);
    await applyTheme(OUT, THEME);
  }
  console.log("Wrote " + OUT);
});
