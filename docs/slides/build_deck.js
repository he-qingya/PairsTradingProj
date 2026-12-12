// Builds the presentation deck from the saved charts and numbers.
// Run from the repo root, after `python -m scripts.presentation_figures`:
//   npm install pptxgenjs   (once, anywhere on NODE_PATH)
//   node docs/slides/build_deck.js
// Output: docs/slides/ETF_Pairs_Arbitrage_Presentation.pptx
//
// Style: white slides, one accent colour (our strategy), greys for everything else,
// findings as titles, tables where we compare things, detail in the speaker notes.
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
    dk1: "1A1A1A", lt1: "FFFFFF", dk2: "1D4E89", lt2: "F3F5F8",
    accent1: "1D4E89", accent2: "9DB4CF", accent3: "7A7A7A", accent4: "C4C4C4",
    accent5: "2E7D5B", accent6: "B03A2E", hlink: "1D4E89", folHlink: "7A7A7A",
  },
};
// hex copies for options that only take hex
const HEX = { ink: "1A1A1A", accent: "1D4E89", tint: "9DB4CF", wash: "EAF0F7", muted: "6B6B6B",
  grey: "B3B3B3", darkGrey: "7A7A7A", rule: "D9D9D9", grid: "E6E6E6", red: "B03A2E" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "ML-Assisted Statistical ETF Pairs Arbitrage";
pres.author = "Lincoln You, He Qingya, Muhammad Syahid";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.6;
const FOOT = "NUS Fintech Society · ML-Assisted ETF Pairs Arbitrage";

// ------------------------------------------------------------------ layouts (all white)
pres.defineSlideMaster({
  title: "COVER",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.7, w: 10.5, h: 2.2, fontSize: 44, bold: true, color: C.text1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.2, w: 10.5, h: 2.3, fontSize: 18, color: C.text1, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "body", type: "body", x: M, y: 1.4, w: 4, h: 1.8, fontSize: 96, bold: true, color: C.accent1, fontFace: "Cambria", valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 3.3, w: W - 2 * M, h: 1.1, fontSize: 40, bold: true, color: C.text1, valign: "top", align: "left" }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: H - 0.45, w: 7, h: 0.3, fontSize: 10, color: "7F7F7F" } } },
  ],
  slideNumber: { x: W - 1.0, y: H - 0.45, w: 0.6, h: 0.3, fontSize: 10, color: "7F7F7F" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.95, fontSize: 26, bold: true, color: C.text1, valign: "middle", align: "left" }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: H - 0.45, w: 7, h: 0.3, fontSize: 10, color: "7F7F7F" } } },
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
function section(sec, num, title, notes) {
  const s = pres.addSlide({ masterName: "SECTION", sectionTitle: sec });
  s.addText(num, { placeholder: "body" });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function presenterTag(s, who) {
  s.addText(who, { x: W - 3.6, y: H - 0.45, w: 2.5, h: 0.3, fontSize: 10, color: "7F7F7F", align: "right", isTextBox: true, objectName: "presenter" });
}
function note(s, text, x, y, w, h, opts = {}) {
  s.addText(text, { x, y, w, h, fontSize: opts.size || 15, color: opts.color || HEX.ink, italic: opts.italic || false, bold: opts.bold || false,
    valign: "top", isTextBox: true, margin: 0, objectName: opts.name || "commentary" });
}
// A plain finance table: rule under the header, hairlines between rows, highlighted rows in a pale wash.
// rows[0] is the header. hl lists body-row indexes (1-based, like rows) to highlight.
function table(s, rows, { x, y, w, colW, hl = [], size = 14, rowH = 0.42, align, name = "table" }) {
  const data = rows.map((r, i) => r.map((c, j) => ({
    text: String(c),
    options: {
      bold: i === 0 || hl.includes(i),
      color: i === 0 ? HEX.muted : (hl.includes(i) ? HEX.accent : HEX.ink),
      fontSize: i === 0 ? size - 2 : size,
      fill: { color: hl.includes(i) ? HEX.wash : "FFFFFF" },
      align: align ? align[j] : (j === 0 ? "left" : "right"),
      valign: "middle",
      border: [{ type: "none" }, { type: "none" },
        { type: "solid", pt: i === 0 ? 1.25 : 0.5, color: i === 0 ? HEX.ink : HEX.rule }, { type: "none" }],
    },
  })));
  s.addTable(data, { x, y, w, colW, rowH, objectName: name });
}
// a big number with a one-line label underneath
function bigNumber(s, x, y, w, big, label, colour) {
  s.addText(big, { x, y, w, h: 1.3, fontSize: 60, bold: true, color: colour || HEX.accent, fontFace: "Cambria", isTextBox: true, margin: 0, valign: "bottom", objectName: "big number" });
  s.addText(label, { x, y: y + 1.4, w, h: 1.1, fontSize: 16, color: HEX.ink, isTextBox: true, margin: 0, valign: "top", objectName: "big number label" });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: "444444", valAxisLabelColor: "6B6B6B", catAxisLabelFontSize: 13, valAxisLabelFontSize: 11,
  dataLabelFontSize: 12, dataLabelColor: "1A1A1A", valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: false };
const T = DATA.test;
const pct = v => (v > 0 ? "+" : "") + v.toFixed(2) + "%";
const pct1 = v => (v > 0 ? "+" : "") + v.toFixed(1) + "%";

// ================================================================== opening
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "COVER", sectionTitle: "Opening" });
s.addText("Can machine learning tell which ETF pairs trades are worth taking?", { placeholder: "title" });
s.addText([
  { text: "ML-Assisted Statistical ETF Pairs Arbitrage", options: { breakLine: true, bold: true, color: HEX.accent } },
  { text: "Lincoln You (Tech Lead) · He Qingya · Muhammad Syahid", options: { breakLine: true } },
  { text: "NUS Fintech Society ML/AI Capstone · December 2026", options: { color: HEX.muted } },
], { placeholder: "body" });
s.addNotes("LINCOLN (30 s). Good afternoon. We built a statistical-arbitrage system on 100 US ETFs to answer one question: once you pay realistic costs, can machine learning tell you which pairs trades are worth taking? The answer is on the next slide. After that I'll show how we got there, why it came out that way, and what we'd do next. Qingya and Syahid will cover the parts they owned.");

s = content("Opening", "Short answer: no. After costs, nothing we built beat cash",
  "LINCOLN (1 min). The answer first. In the one final test, 2024 to December 2026, our frozen ML strategy lost 1.68% and cash made zero. We ran 200 random filters that took the same number of trades, and 72% of them did better, so the model had no skill. No strategy in any period has a t-stat clearly above zero. We do know why. Our pairs make about 2 to 5 dollars a trade before costs, and costs take about 2.50. The rest of the talk covers how we built it, how we tested it without fooling ourselves, and what that tells us to do next.");
bigNumber(s, M, 1.9, 3.7, "-1.68%", "ML filter in the one final test, 2024 to Dec 2026. Cash made 0%.", HEX.red);
bigNumber(s, M + 4.1, 1.9, 3.7, "72%", "of 200 random filters with the same trade count beat the model");
bigNumber(s, M + 8.2, 1.9, 3.9, "$2-5", "earned per trade before costs, against about $2.50 of fees and borrow");
note(s, "Sharpe -0.51 · 31 trades · test ROC-AUC 0.51 · largest t-stat anywhere 0.62", M, 5.6, W - 2 * M, 0.5, { size: 14, color: HEX.muted, name: "footnote" });
presenterTag(s, "Lincoln");

s = content("Opening", "When two ETFs that move together drift apart, we buy the laggard and short the leader",
  "LINCOLN (45 s). XLE and XOP are two oil ETFs. In the formation year, shaded grey, we fit the line between their log prices and measure the usual size of the gap. In the trading half we only watch the z-score of that gap. Past plus or minus 2 we enter: buy the cheap one, short the expensive one, 1,000 dollars each. At 0.5 the gap has closed and we exit. At 3.5 we stop out, and after 20 days we time out. Long one, short the other cancels most of the market's moves, so the profit has to come from the gap closing.");
s.addImage(fit("02_example_pair_XLE_XOP", M, 1.4, 7.9, 5.5));
table(s, [
  ["Rule", "Setting"],
  ["Formation", "12 months: fit alpha, beta, gap mean and spread"],
  ["Trading", "6 months, all numbers frozen"],
  ["Enter", "|z| above 2"],
  ["Exit", "|z| back to 0.5"],
  ["Stop", "|z| beyond 3.5"],
  ["Time out", "20 trading days"],
  ["Size", "$1,000 long, $1,000 short"],
  ["Timing", "Signal at the close, trade next open"],
], { x: M + 8.15, y: 1.6, w: W - 2 * M - 8.15, colW: [1.15, W - 2 * M - 8.15 - 1.15], size: 13, rowH: 0.5, align: ["left", "left"], name: "rules table" });
presenterTag(s, "Lincoln");

s = content("Opening", "Each phase reads the saved output of the one before, so every number traces back to one frozen dataset",
  "LINCOLN (45 s). This is the whole system. We downloaded the data once and froze it, so all three of us worked from identical numbers. Every number in the seven trading rules lives in one config file. Pair selection, the backtester, the ML filter and the final test each read the previous phase's saved output. The final test ran exactly once. After it, our research used train and validation years only. Each phase had a reviewed checkpoint, and every decision is written up in our decision diary.");
s.addImage(fit("00_pipeline", M, 1.45, W - 2 * M, 2.9));
table(s, [
  ["Safeguard", "What it meant in practice"],
  ["Frozen data", "100 ETFs, 2011 to 4 Dec 2026, downloaded once"],
  ["Rules first", "7 rules locked in one config file before any results"],
  ["Test once", "2024 to Dec 2026 sealed until the single final run"],
  ["Leakage tests", "7 automatic checks run on every change"],
], { x: M, y: 4.6, w: W - 2 * M, colW: [2.6, W - 2 * M - 2.6], size: 14, rowH: 0.4, align: ["left", "left"], name: "safeguards table" });
presenterTag(s, "Lincoln");

// ================================================================== 1. build
pres.addSection({ title: "Build" });
section("Build", "01", "Build", "LINCOLN (5 s). First, how we built it.");

s = content("Build", "100 liquid US ETFs, cut into 30 rolling windows of 12 months learning and 6 months trading",
  "LINCOLN (45 s). The universe is 100 liquid ETFs in five groups. We cut history into 30 rolling windows: 12 months to fit pairs, then 6 months to trade them with everything locked, then roll forward 6 months. 18 windows train, 6 validate, 6 are the sealed test. We kept same-index twins like SPY and IVV on purpose because they show why naive pair methods fail. Closed funds are missing, and we say so.");
s.addImage(fit("01_windows", M, 1.4, 7.6, 5.5));
table(s, [["Split", "Windows", "Trading years"], ["Train", "18", "2012-20"], ["Validation", "6", "2021-23"], ["Test (sealed)", "6", "2024-26"]],
  { x: M + 7.9, y: 1.6, w: W - 2 * M - 7.9, colW: [1.6, 1.1, W - 2 * M - 7.9 - 2.7], size: 14, hl: [3], name: "split table" });
table(s, [["ETF group", "Count"], ["Sector", "34"], ["Country", "26"], ["Broad market", "16"], ["Bond", "14"], ["Commodity", "10"]],
  { x: M + 7.9, y: 3.85, w: W - 2 * M - 7.9, colW: [W - 2 * M - 7.9 - 1.2, 1.2], size: 14, rowH: 0.38, name: "universe table" });
note(s, "Pairs are re-picked every 6 months. Closed ETFs are missing (survivorship bias).", M + 7.9, 6.35, W - 2 * M - 7.9, 0.6, { size: 12, color: HEX.muted, name: "footnote" });
presenterTag(s, "Lincoln");

s = content("Build", "Clustering cuts the number of tests 30-fold, so far fewer fluke pairs reach the screen",
  "SYAHID (1 min 15 s). The core problem in pair selection is multiple testing. With 100 ETFs there are about 4,800 possible pairs. Test them all at a 5% bar and about 240 pass by luck, things like long-term bonds against oil drillers. So we cluster first. PCA turns each ETF's daily returns into a five-number fingerprint, and OPTICS groups ETFs with similar fingerprints and leaves the loners out. We only test pairs inside a cluster, about 158 a window instead of 4,800. A strict four-rule screen then keeps about 15. We added the positive-beta rule ourselves after finding that one in five cointegration-only pairs moved in opposite directions. That's a doubled market bet, not a hedge. The rule made returns slightly worse and we kept it anyway, because without it the strategy isn't what it says it is.");
s.addImage(fit("02_selection_funnel", M, 1.4, 7.9, 5.5));
table(s, [["Screen rule", "Pass if"], ["Engle-Granger test", "p < 0.05"], ["Half-life", "1 to 60 days"], ["Mean crossings", "12 or more"], ["Hedge ratio (beta)", "above 0"]],
  { x: M + 8.2, y: 1.6, w: W - 2 * M - 8.2, colW: [2.3, W - 2 * M - 8.2 - 2.3], size: 14, align: ["left", "left"], name: "screen table" });
table(s, [["Per window", "Pairs"], ["All possible pairs", "~4,836"], ["Tested inside clusters", "~158"], ["Kept after the screen", "~15"]],
  { x: M + 8.2, y: 4.0, w: W - 2 * M - 8.2, colW: [2.9, W - 2 * M - 8.2 - 2.9], size: 14, hl: [3], name: "funnel table" });
note(s, "PCA: 5 components, 77% of daily movement. 83% of kept pairs share an ETF group (27% without clustering).", M + 8.2, 6.0, W - 2 * M - 8.2, 0.9, { size: 12, color: HEX.muted, name: "footnote" });
presenterTag(s, "Syahid");

s = content("Build", "The clusters make economic sense, and OPTICS gave the tightest groups with the fewest tests",
  "SYAHID (45 s, skip if running long). This is the first window's map. Each dot is an ETF, placed by its fingerprint and coloured by cluster. It's what a person would draw by hand: the bond funds, the energy funds, gold and silver, US banks. Grey ETFs fit no group and are never paired. We compared OPTICS with DBSCAN and k-means and chose on training windows only. One thing we didn't expect: clustering barely changes the pass rate, 9.4% inside clusters against 8.2% overall. Its value is throwing out nonsense candidates before we test them.");
s.addImage(fit("02_cluster_map_W01", M, 1.4, 7.5, 5.5));
table(s, [["Method", "Tests per window", "Silhouette"], ["OPTICS (ours)", "158", "0.58"], ["DBSCAN", "542", "0.56"], ["k-means", "641", "0.45"]],
  { x: M + 7.8, y: 1.6, w: W - 2 * M - 7.8, colW: [1.7, 1.45, W - 2 * M - 7.8 - 3.15], size: 14, hl: [1], name: "clusterer table" });
note(s, "Settings chosen on training windows only. Pass rate inside clusters 9.4% vs 8.2% for all pairs: the gain is fewer nonsense candidates, not easier tests.",
  M + 7.8, 3.6, W - 2 * M - 7.8, 2.0, { size: 14 });
presenterTag(s, "Syahid");

s = content("Build", "One shared backtester replays every strategy under the same rules and costs",
  "LINCOLN (45 s). Here's one real trade. The signal fires at the close when z crosses 2, we enter at the next open, the gap closes eight days later, and we exit at the next open. Gross 19 dollars, about 2.30 in fees and borrow, net 17. Every strategy, ours and the baselines, runs through this one engine with the same costs. The test years stayed locked behind a flag until the final run.");
s.addImage(fit("03_annotated_trade", M, 1.4, 7.9, 5.5));
table(s, [["Assumption", "Value"], ["Fee per leg, each trade", "0.05%"], ["Borrow on the short leg", "1% a year"], ["Cost stress tests", "2x and 4x"],
  ["Slots", "10 x $1,000 a side"], ["Max positions per ETF", "2"], ["After a stop", "pair blocked for the window"]],
  { x: M + 8.2, y: 1.6, w: W - 2 * M - 8.2, colW: [2.4, W - 2 * M - 8.2 - 2.4], size: 13, rowH: 0.48, name: "cost table" });
note(s, "Trades are hand-checked in the tests. Test years were locked behind a flag.", M + 8.2, 5.2, W - 2 * M - 8.2, 0.8, { size: 12, color: HEX.muted, name: "footnote" });
presenterTag(s, "Lincoln");

s = content("Build", "Our pairs beat both textbook baselines, but on validation nothing beat cash after costs",
  "LINCOLN (45 s). Before any machine learning, our cluster pairs clearly beat both classic baselines, with much smaller drawdowns. But on validation even ours lost 1%, and nothing beat cash. Only one trade in four converged and almost a third hit the stop. That gave the ML filter its job: skip the signals that won't converge. We left the distance baseline exactly as the textbook describes it. Quietly improving the method you're trying to beat makes the comparison meaningless.");
s.addImage(fit("03_equity_train_val", M, 1.35, 10.6, 3.5));
table(s, [["Strategy", "Train 2012-20", "Validation 2021-23"], ["Our pairs", "+3.4%", "-1.0%"], ["Cointegration only", "-10.7%", "-22.8%"], ["Distance", "-19.6%", "-3.9%"], ["Cash", "0.0%", "0.0%"]],
  { x: M, y: 5.0, w: 7.2, colW: [3.0, 2.0, 2.2], size: 14, rowH: 0.36, hl: [1], name: "baseline table" });
note(s, "Only 1 in 4 trades converged and 31% hit the stop. That gap is what the ML filter had to close.", M + 7.7, 5.1, W - 2 * M - 7.7, 1.4, { size: 16, bold: true, color: HEX.accent });
presenterTag(s, "Lincoln");

s = content("Build", "We chose the ML filter on validation Sharpe, with a 20-trade minimum set before any results",
  "QINGYA (1 min 15 s). For each signal I built ten features using only data up to that day's close, things like the z-score, half-life, correlation, VIX and days into the window. The label is whether the gap converged before a stop or timeout. I trained logistic regression and XGBoost on 2012 to 2020 and chose the model and threshold by after-cost Sharpe on 2021 to 2023. A rule we wrote before seeing any results said a choice needs at least 20 validation trades. Without it, the winner would have been a model with four trades, and four trades is luck. We kept the rule. The chosen XGBoost made plus 0.70% on validation over 27 trades. Then we froze the config, the model, the threshold and the features before the test.");
s.addImage(fit("04_threshold_sweep", M, 1.35, 10.6, 3.35));
table(s, [["Set-up", ""], ["Label", "Gap converges before stop or timeout"], ["Features", "10, known at the signal close"],
  ["Models", "Logistic regression x3, XGBoost depth 2 and 3"]],
  { x: M, y: 4.9, w: 5.9, colW: [1.4, 4.5], size: 14, rowH: 0.44, align: ["left", "left"], name: "ml setup table" });
table(s, [["Choice", ""], ["Pick rule", "Best validation Sharpe, 20+ trades"], ["Chosen", "XGBoost depth 3, threshold 0.30"],
  ["Validation", "+0.70%, Sharpe 0.22, 27 trades"]],
  { x: M + 6.2, y: 4.9, w: W - 2 * M - 6.2, colW: [1.5, W - 2 * M - 6.2 - 1.5], size: 14, rowH: 0.44, hl: [2, 3], align: ["left", "left"], name: "ml choice table" });
presenterTag(s, "Qingya");

// ================================================================== 2. final test
pres.addSection({ title: "The final test" });
section("The final test", "02", "The final test", "QINGYA (5 s). Then we opened the sealed test, once.");

s = content("The final test", "In the one final test, the frozen filter lost 1.68% while cash made nothing",
  "QINGYA (45 s). This is the one final test, run once with the frozen model. At normal costs our filter lost 1.68% and cash made zero. Cointegration-only made plus 1.55%, the only positive number here, and the next slide shows why that doesn't hold up. Our pairs without the filter lost 7.43%, so the filter did cut losses. We did not retrain or retune after seeing this. Validation was used to choose the model, so only this test counts.");
const lab = ["Cointegration only", "Cash", "200 random filters (avg)", "ML filter (ours)", "Distance (textbook)", "Our pairs, no filter"];
s.addChart(pres.charts.BAR, [{ name: "Final test return, 1x costs (%)", labels: lab,
  values: [T.coint[0], 0, DATA.random_test, T.ml_filtered[0], T.distance[0], T.ml_nofilter[0]] }], {
  x: M, y: 1.45, w: W - 2 * M, h: 5.4, barDir: "bar", chartColors: [HEX.grey, HEX.grey, HEX.grey, HEX.accent, HEX.grey, HEX.tint], barGapWidthPct: 60,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.00\"%\";-0.00\"%\";0.00\"%\"", valAxisHidden: true, valGridLine: { style: "none" },
  showLegend: false, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -9, valAxisMaxVal: 3, ...chartText, catAxisLabelFontSize: 14,
  dataLabelFontSize: 14, valGridLine: { style: "none" }, objectName: "final test chart" });
note(s, "Total return on the $10,000 account, 2024 to 4 Dec 2026, normal costs", M, 6.65, 8, 0.35, { size: 12, color: HEX.muted, name: "footnote" });
presenterTag(s, "Qingya");

s = content("The final test", "Double the costs and cointegration's +1.55% becomes -14%. Ours loses least but still loses",
  "QINGYA (1 min). Now the same test at higher costs. When costs double, cointegration-only falls to minus 14%, because it trades about 650 times, mostly on fluke pairs. Our filter is the least sensitive to costs because it only trades 31 times, but it is still negative at every cost level. Its 31 trades: 8 converged, 13 stopped, 10 timed out. Maximum drawdown was 3%.");
table(s, [["Final test, 2024 to Dec 2026", "1x costs", "2x costs", "4x costs"],
  ["ML filter (ours)", pct(T.ml_filtered[0]), pct(T.ml_filtered[1]), pct(T.ml_filtered[2])],
  ["Cointegration only", pct(T.coint[0]), pct(T.coint[1]), pct(T.coint[2])],
  ["Our pairs, no filter", pct(T.ml_nofilter[0]), pct(T.ml_nofilter[1]), pct(T.ml_nofilter[2])],
  ["Distance (textbook)", pct(T.distance[0]), pct(T.distance[1]), pct(T.distance[2])],
  ["Cash", "0.00%", "0.00%", "0.00%"]],
  { x: M, y: 1.7, w: 8.4, colW: [3.3, 1.7, 1.7, 1.7], size: 18, rowH: 0.66, hl: [1], name: "cost stress table" });
bigNumber(s, M + 9.0, 1.6, 3.2, "31", "trades for the ML filter: 8 converged, 13 stopped, 10 timed out");
bigNumber(s, M + 9.0, 4.2, 3.2, "-0.51", "Sharpe for the ML filter, max drawdown -3.0%", HEX.red);
presenterTag(s, "Qingya");

s = content("The final test", "Random filters with the same trade count did better, and the AUC fell to a coin flip",
  "QINGYA (1 min 15 s). The filter lost less than trading every signal. Is that skill? The fair comparison is a random filter that takes the same number of trades. I ran 200 of them through the same backtester. On validation they matched the model. On the test, 72% beat it. The ROC curves agree: 0.88 on the training years, 0.58 on validation, 0.51 on the test. The model memorised noise in the training years. What helped was trading less, not the model's ranking.");
s.addImage(fit("04_random_filters", M, 1.4, 7.9, 3.1));
s.addImage(fit("04_roc_curves", M + 8.2, 1.4, W - 2 * M - 8.2, 3.6));
table(s, [["Period", "Model", "Random avg", "Random beat it", "ROC-AUC"],
  ["Train 2012-20", "", "", "", "0.88"], ["Validation 2021-23", "+0.70%", "+0.66%", "48%", "0.58"], ["Test 2024-26", "-1.68%", "-0.80%", "72%", "0.51"]],
  { x: M, y: 4.85, w: 7.9, colW: [2.3, 1.3, 1.5, 1.6, 1.2], size: 14, rowH: 0.42, hl: [3], name: "skill table" });
note(s, "Top SHAP features: days into the window, spread std, 60-day correlation, half-life. That shows what the model used, not that it had an edge.",
  M + 8.2, 5.2, W - 2 * M - 8.2, 1.5, { size: 13, italic: true, color: HEX.muted });
presenterTag(s, "Qingya");

s = content("The final test", "No strategy's return is significantly above zero in any period",
  "QINGYA (30 s). Sharpe tells you how good a return is. The t-stat tells you whether to believe it. We used Newey-West because one trade lasts up to 20 days, so neighbouring days are linked. Nothing is significantly above zero anywhere. The only significant result is negative: distance, which pays fees on near-twins. We aren't hiding a winner. There isn't one.");
s.addImage(fit("05_t_stats", M, 1.4, 8.3, 5.5));
table(s, [["Newey-West t-stat", "Value"], ["Largest anywhere (our pairs, train)", "0.62"], ["ML filter, test", "-0.90"], ["ML filter, test p-value", "0.37"], ["Distance, test", "-7.6"]],
  { x: M + 8.55, y: 1.6, w: W - 2 * M - 8.55, colW: [2.9, W - 2 * M - 8.55 - 2.9], size: 13, hl: [2], name: "t-stat table" });
note(s, "Rule of thumb: t is about Sharpe x √years, so three test years need a Sharpe above 1.1 to reach t = 2.", M + 8.55, 4.2, W - 2 * M - 8.55, 1.5, { size: 14 });
presenterTag(s, "Qingya");

// ================================================================== 3. diagnose and optimise
pres.addSection({ title: "Diagnose and optimise" });
section("Diagnose and optimise", "03", "Diagnose, then optimise", "LINCOLN (10 s). Before trying to fix anything, we asked where the money goes. All of this research used only train and validation years, and none of it changed the official results.");

const D = DATA.diag;
const usd = v => (v < 0 ? "-$" : "+$") + Math.abs(v).toFixed(2);
s = content("Diagnose and optimise", "Our pairs earn $2-5 a trade before costs, and costs take about $2.50",
  "LINCOLN (1 min 15 s). We replayed every signal from 2012 to 2023 on its own and split each trade into gross profit, fees and borrow. Our cluster pairs do have an edge: about 2 dollars a trade in training and 5 in validation, before costs. The baselines have almost none. Costs take about 2.50 a trade, so the edge and the fees are the same size and the fees decide which way it goes. That's why doubling costs hurts so much. The ML filter isn't the main problem. Most gaps are just too small to pay for the trade.");
table(s, [["USD per trade, $1,000 legs", "Gross", "Costs", "Net"],
  ["Our pairs, train", usd(D.ml_train[0]), usd(D.ml_train[1]), usd(D.ml_train[2])],
  ["Our pairs, validation", usd(D.ml_val[0]), usd(D.ml_val[1]), usd(D.ml_val[2])],
  ["Cointegration, train", usd(D.coint_train[0]), usd(D.coint_train[1]), usd(D.coint_train[2])],
  ["Cointegration, validation", usd(D.coint_val[0]), usd(D.coint_val[1]), usd(D.coint_val[2])],
  ["Distance, train", usd(D.distance_train[0]), usd(D.distance_train[1]), usd(D.distance_train[2])],
  ["Distance, validation", usd(D.distance_val[0]), usd(D.distance_val[1]), usd(D.distance_val[2])]],
  { x: M, y: 1.6, w: 7.4, colW: [3.5, 1.3, 1.3, 1.3], size: 16, rowH: 0.58, hl: [1, 2], name: "gross vs net table" });
note(s, "Every 2012-23 signal replayed on its own. A third of signals stop (about -$14 each) and a quarter converge (+$15 to +$26). On average only 2.4 to 2.7 of the 10 slots are in use.",
  M, 5.85, 7.4, 1.0, { size: 13, color: HEX.muted, name: "footnote" });
bigNumber(s, M + 8.1, 1.5, 4.0, "$2-5", "gross edge per trade on our pairs, before costs");
bigNumber(s, M + 8.1, 4.1, 4.0, "$2.50", "fees and borrow per trade. The fees decide the sign.", HEX.darkGrey);
presenterTag(s, "Lincoln");

s = content("Diagnose and optimise", "Small gaps lose money and gaps over 10x the fee make money, in both periods",
  "LINCOLN (30 s, skip if running long). Most ways of slicing the data flip sign between train and validation, which means they're noise. This one doesn't. Trades whose expected gap is under five times the fee lose money in both periods. Trades over ten times the fee make money in both. That gave us one clear idea to test: only enter when the gap is big enough to pay for itself.");
s.addImage(fit("06_net_by_gap", M, 1.35, W - 2 * M, 5.0));
note(s, "Expected gap = dollars made if the spread fully closes, compared with the $2 round-trip fee. Under 5x the fee: -$1.6 to -$4.4 a trade. Over 10x: +$0.2 to +$6.3.",
  M, 6.45, W - 2 * M, 0.55, { size: 13, color: HEX.muted, name: "footnote" });
presenterTag(s, "Lincoln");

s = content("Diagnose and optimise", "We tried 87 configurations and picked on train only. Most ideas that shine on train land near zero later",
  "LINCOLN (1 min 15 s). Then we optimised, carefully. 87 configurations, picked by a rule we fixed in advance using training years only, then checked on validation. Each grey dot is an idea. The ones that look great on train mostly land near zero on validation, which is what a weak edge plus overfitting looks like. The rule picked cost-aware entry, which helped in both periods and helped most at higher costs. The textbook upgrades made things worse. A one-year beta is noisy, and the Kalman filter chases noise. Finally we deflated the Sharpe for having tried 87 things. It came out at 0.19, nowhere near convincing.");
s.addImage(fit("06_variants_train_vs_val", M, 1.4, 7.4, 5.5));
table(s, [["Idea (validation return)", "Result"], ["Cost-aware entry, gap ≥ 10x fee", "-1.0% → -0.3%"], ["Same, at 2x costs", "-5.0% → -0.6%"],
  ["Beta-weighted legs", "-2.1%"], ["Kalman hedge ratio", "-3% to -11%"], ["Deflated Sharpe after 87 tries", "0.19"]],
  { x: M + 7.7, y: 1.6, w: W - 2 * M - 7.7, colW: [3.0, W - 2 * M - 7.7 - 3.0], size: 13, rowH: 0.5, hl: [1, 2], name: "variants table" });
note(s, "Pick rule, fixed in advance: best train Sharpe, 150+ trades, profitable at 2x costs. A convincing deflated Sharpe would be 0.95.",
  M + 7.7, 4.85, W - 2 * M - 7.7, 1.2, { size: 13, color: HEX.muted, name: "footnote" });
presenterTag(s, "Lincoln");

s = content("Diagnose and optimise", "A labelled second look at 2024-26: cost-aware entry loses less, but it still loses",
  "LINCOLN (45 s). We committed the pick to git, then took one second look at the test years. We label it clearly as not a clean test, because we'd already seen those years. Cost-aware entry lost 6.1% instead of 7.4%, and at double costs 5.3% instead of 11.6%. Skipping hopeless trades cuts the losses, but half its trades still hit the stop. So we recommend changing nothing in the official build, and we present this as future work to test on new data.");
s.addChart(pres.charts.BAR, [
  { name: "Frozen rules, our pairs (official)", labels: ["1x costs", "2x costs", "4x costs"], values: T.ml_nofilter.map(v => Math.round(v * 10) / 10) },
  { name: "Cost-aware entry, gap ≥ 10x fee", labels: ["1x costs", "2x costs", "4x costs"], values: DATA.second },
], { x: M, y: 1.45, w: 7.1, h: 5.35, barDir: "col", barGrouping: "clustered", chartColors: [HEX.grey, HEX.accent], showValue: true,
  dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", valAxisLabelFormatCode: "0\"%\"", showLegend: true, legendPos: "t", legendFontSize: 12,
  showTitle: false, ...chartText, objectName: "second look chart" });
table(s, [["2024 to Dec 2026", "Frozen", "Cost-aware"], ["1x costs", pct1(T.ml_nofilter[0]), pct1(DATA.second[0])], ["2x costs", pct1(T.ml_nofilter[1]), pct1(DATA.second[1])], ["4x costs", pct1(T.ml_nofilter[2]), pct1(DATA.second[2])]],
  { x: M + 7.4, y: 1.6, w: W - 2 * M - 7.4, colW: [1.9, 1.2, W - 2 * M - 7.4 - 3.1], size: 14, name: "second look table" });
note(s, "Not a clean test: we had already seen these years. The pick was committed to git first and ran once. 58 of 113 trades still hit the stop.",
  M + 7.4, 3.6, W - 2 * M - 7.4, 1.4, { size: 13, color: HEX.muted });
note(s, "Decision: keep the official build frozen. Cost-aware entry is our lead future work.", M + 7.4, 5.1, W - 2 * M - 7.4, 1.0, { size: 15, bold: true, color: HEX.accent });
presenterTag(s, "Lincoln");

// ================================================================== 4. demo and close
pres.addSection({ title: "Demo and close" });
s = section("Demo and close", "04", "Live demo",
  "SYAHID (3 min). Open the app (wake it 10 minutes early). 1) Overview: point at the headline. 2) ETF universe map: window W01, OPTICS; grey dots fit no group. 3) Pair explorer: validation window W19, EEM / IEMG. Show the entry, exit and stop lines and the trade markers. It passed every test, then broke apart in spring 2021 and hit the stop. 4) Backtest vs baselines: final test, normal costs then 2x; cointegration's +1.55% becomes -14%. 5) Final test and model: random-filter histogram and SHAP. 6) If there's time, the Pair lab with the default EEM / FXI 2022: a trade where the gap closed still lost money, because with a beta of 0.37 equal-dollar legs leave market exposure. If the app hasn't loaded in 30 seconds, switch to the backup video tab and keep talking. Full script: docs/PRESENTER_SCRIPT.md.");
s.addText([
  { text: "pairstradingproject-nus-ml.streamlit.app", options: { breakLine: true, bold: true, color: HEX.accent } },
  { text: "Overview, universe map, pair explorer, backtests, final test and model, Pair lab. Results pages read frozen files only, so every number matches this deck.", options: { color: HEX.muted } },
], { x: M, y: 4.5, w: W - 2 * M, h: 1.4, fontSize: 18, valign: "top", isTextBox: true, objectName: "demo link" });
presenterTag(s, "Syahid");

s = content("Demo and close", "What we found, and the limits we want you to know about",
  "LINCOLN (1 min). Three findings. Clustering picks better pairs than the textbook methods, and they're the only pairs with a real edge before costs. That edge is about the size of the fees, so after costs nothing reliably beats cash. And the ML filter showed no skill, because we asked it the wrong question: will the gap close, rather than will the trade pay. On the right are the limitations: survivorship bias, equal-dollar legs, validation reused for two choices, near-twin ETFs, small samples and a simple cost model. None of these would turn the result positive. Most would make it worse.");
table(s, [["Finding", "Evidence"],
  ["Our pairs are better", "Only PCA + OPTICS pairs have a pre-cost edge; both baselines lose"],
  ["The edge is about the size of the fees", "$2-5 a trade before costs vs about $2.50 of costs; no t-stat above 0.62"],
  ["The ML filter had no skill", "Test AUC 0.51; random filters beat it 72% of the time; it predicted 'converges', not 'pays'"]],
  { x: M, y: 1.6, w: 6.5, colW: [2.2, 4.3], size: 14, rowH: 0.95, align: ["left", "left"], name: "findings table" });
table(s, [["Limitation", "Effect on the result"],
  ["Closed ETFs are missing", "Flatters every strategy"],
  ["Equal-dollar legs", "Leaves some market exposure; beta-weighting tested worse"],
  ["Validation chose model and threshold", "Validation numbers are optimistic"],
  ["Near-twin ETFs", "Weakens the distance baseline"],
  ["31 test trades, slots mostly idle", "Wide uncertainty"],
  ["Simple cost model", "No bid-ask or hard-to-borrow fees, so real costs are higher"]],
  { x: M + 6.9, y: 1.6, w: W - 2 * M - 6.9, colW: [2.6, W - 2 * M - 6.9 - 2.6], size: 13, rowH: 0.62, align: ["left", "left"], name: "limitations table" });
presenterTag(s, "Lincoln");

s = content("Demo and close", "Next we would change the target to 'profitable after costs' and test it on new data",
  "LINCOLN (45 s). With three more months, first we'd combine cost-aware entry with an ML target of 'profitable after costs', and test it on data we haven't seen: 2027 onward, or paper trading. That target already ranked validation trades better, AUC 0.63 against 0.52, though that's not convincing yet. Second, a bigger and less similar universe, so we use more than two or three of our ten slots. Third, cheaper execution. We chose not to bolt any of this onto the submission, because we could only check it on years we've already seen.");
table(s, [["", "Next step", "Why", "How we'd test it"],
  ["1", "Cost-aware entry + 'profitable after costs' target", "Validation AUC 0.63 vs 0.52 for the frozen model", "2027+ data or paper trading"],
  ["2", "More, and less similar, pairs", "Only 2-3 of 10 slots used; need bigger gaps", "Larger universe or single stocks"],
  ["3", "Cheaper execution", "Costs are the size of the edge", "Trade at the close, net opposite trades"],
  ["4", "Pairs across ETF groups", "Positive in both periods, but under 50 trades each", "Treat as a lead, not a finding"]],
  { x: M, y: 1.7, w: W - 2 * M, colW: [0.5, 4.0, 4.1, W - 2 * M - 8.6], size: 15, rowH: 0.9, hl: [1], align: ["left", "left", "left", "left"], name: "next steps table" });
presenterTag(s, "Lincoln");

s = pres.addSlide({ masterName: "COVER", sectionTitle: "Demo and close" });
s.addText("We built it carefully, tested it once, and can explain why it doesn't beat cash", { placeholder: "title" });
s.addText([
  { text: "Live app: pairstradingproject-nus-ml.streamlit.app", options: { breakLine: true } },
  { text: "Repo: github.com/ETF-Pair-Arbitrage-ML/PairsTradingProj", options: { breakLine: true } },
  { text: "Every chart rebuilds with python -m scripts.presentation_figures", options: { breakLine: true, color: HEX.muted } },
  { text: " ", options: { breakLine: true } },
  { text: "Thank you. Questions?", options: { bold: true, color: HEX.accent } },
], { placeholder: "body" });
s.addNotes("LINCOLN (20 s). To sum up: we built it carefully, tested it once, and we can explain exactly why it doesn't beat cash and what might. Everything is in the repo, and every chart rebuilds from saved files. Thank you. We're happy to take questions. (Q&A answers: docs/LEARNING_GUIDE.md, 'Likely judge questions'. Appendix slides follow for backup.)");

// ================================================================== appendix (plain)
pres.addSection({ title: "Appendix" });
section("Appendix", "A", "Appendix: every other chart, for Q&A");
function wideSlide(title, img) {
  const t = content("Appendix", title, "Backup slide for Q&A. Source and plain-English explanation: docs/LEARNING_GUIDE.md.");
  t.addImage(fit(img, M, 1.4, W - 2 * M, 5.5));
}
const appendix = [
  ["01_universe", "The universe: 100 ETFs in five groups; 94 to 100 usable per window"],
  ["01_prices_vs_returns", "Prices wander, returns move together: why PCA uses daily returns"],
  ["02_pca_variance", "Five principal components explain 77% of daily movement on average"],
  ["02_clusterer_comparison", "OPTICS vs DBSCAN vs k-means, average of 30 windows"],
  ["02_multiple_testing", "Multiple testing: pairs that pass vs pairs expected to pass by luck"],
  ["02_beta_distribution", "Testing every pair lets through opposite-moving 'pairs'; beta ≤ 0 is now rejected"],
  ["03_exit_reasons", "How trades end, train and validation"],
  ["03_cost_stress_train_val", "Train and validation returns at 1x, 2x and 4x costs"],
  ["A4_baseline_equity_official", "Official baseline equity curves"],
  ["04_label_balance", "Label mix: only about 1 in 4 signals converge"],
  ["04_shap_importance", "SHAP feature influence, validation and test"],
  ["A3_shap_distribution_test", "SHAP values for every test signal"],
  ["00_headline_final_test", "Final test returns, including the random-filter average"],
  ["05_test_cost_stress", "Final test returns at 1x, 2x and 4x costs"],
  ["05_test_equity_drawdown", "Final test equity curves and drawdowns"],
  ["05_test_by_year", "Final test by calendar year"],
  ["06_gross_vs_net", "Gross profit, costs and net profit per trade, every 2012-23 signal replayed alone"],
  ["06_exits", "Stops outnumber convergences and wipe out their gains"],
  ["06_grid_entry_stop", "Entry x stop grid: the train-best cell fails on validation"],
  ["A1_grid_exit_timeout", "Exit x timeout grid: no region is good in both periods"],
  ["A2_variants_sharpe_train_vs_val", "All variant and grid runs by Sharpe, train vs validation"],
  ["06_research_summary", "Cost-aware entry vs frozen rules in all three periods"],
  ["06_second_look", "Second look at 2024-26 (not a clean test)"],
  ["A5_research_gross_vs_net_original", "Research original: gross vs net per trade"],
  ["A6_research_net_by_gap_original", "Research original: net profit by expected gap"],
  ["A7_phase6_pca_variance", "Syahid's method figure: PCA variance explained per window"],
  ["A8_phase6_clusterer_comparison", "Syahid's method figure: OPTICS vs DBSCAN vs k-means"],
  ["A9_phase6_example_pair", "Syahid's method figure: EWH / MCHI in W14, one stop wipes out three convergences"],
].filter(([img]) => DATA.img[img]);
appendix.forEach(([img, title], i) => wideSlide(`A${i + 1}. ${title}`, img));

s = content("Appendix", `A${appendix.length + 1}. Leakage review: seven automatic checks, all passing`,
  "Backup for Q&A on look-ahead bias. Each check is a test in common/tests/test_leakage.py.");
table(s, [["#", "Could the future have leaked in?", "How we checked", "Result"],
  ["1", "Learn on the past, trade the future", "Formation ends before trading, windows never overlap", "Pass"],
  ["2", "Pair numbers from formation only", "120 pairs refitted on formation prices", "Identical to 8 dp"],
  ["3", "Act on a signal only the next day", "All 5,244 saved trades enter at the next open", "Pass"],
  ["4", "z from the frozen fit", "40 signal-day z-scores recomputed", "Pass"],
  ["5", "Features use only past data", "Scramble all prices after a date; earlier features unchanged", "Pass"],
  ["6", "Purge at the training cutoff", "1,013 training rows equal the purged set", "Pass (safe by design)"],
  ["7", "Model chosen without test years", "Model file hash matches the final-test manifest", "Pass"]],
  { x: M, y: 1.5, w: W - 2 * M, colW: [0.5, 3.6, 5.6, 2.43], size: 14, rowH: 0.6, align: ["left", "left", "left", "left"], name: "leakage table" });

pres.writeFile({ fileName: OUT }).then(async () => {
  const theme = process.env.APPLY_THEME_JS;
  if (theme) {
    const { applyTheme } = require(theme);
    await applyTheme(OUT, THEME);
  }
  console.log("Wrote " + OUT);
});
