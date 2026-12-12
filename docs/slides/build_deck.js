// Builds the presentation deck from the saved charts and numbers.
// Run from the repo root, after `python -m scripts.presentation_figures`:
//   npm install pptxgenjs   (once, anywhere on NODE_PATH)
//   node docs/slides/build_deck.js
// Output: docs/slides/ETF_Pairs_Arbitrage_Presentation.pptx
//
// Structure: the talk walks through the method in 11 steps (what we did, how, why, what it showed).
// Every chart is built by code: native PowerPoint charts from deck_data.json, or matplotlib charts
// from scripts/presentation_figures.py. There is no appendix; every chart sits in its step.
// Style: white slides, one accent colour for our strategy, greys for everything else,
// a short title, a "Key finding" box on chart slides, explanations in the speaker notes.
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
const HEX = { ink: "1A1A1A", accent: "1D4E89", tint: "9DB4CF", wash: "EAF0F7", muted: "6B6B6B",
  grey: "B3B3B3", light: "D6D6D6", darkGrey: "7A7A7A", rule: "D9D9D9", grid: "E6E6E6", red: "B03A2E", green: "2E7D5B" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "ML-Assisted Statistical ETF Pairs Arbitrage";
pres.author = "Lincoln You, He Qingya, Muhammad Syahid";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.75;
const FOOT = "NUS Fintech Society · ML-Assisted ETF Pairs Arbitrage";
const STEPS = ["Problem and goal", "Data and safeguards", "Grouping similar ETFs", "Pair selection", "Trading rules and backtester",
  "Baseline backtest", "ML trade filter", "Final test", "Diagnose and optimise", "Live demo", "Learnings and next steps"];

// ------------------------------------------------------------------ layouts (all white)
pres.defineSlideMaster({
  title: "COVER",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.6, w: 10.8, h: 2.3, fontSize: 44, bold: true, color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.25, w: 10.8, h: 2.3, fontSize: 18, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "STEP",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.55, w: W - 2 * M, h: 0.75, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: H - 0.45, w: 7, h: 0.3, fontSize: 10, color: "7F7F7F", margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: H - 0.45, w: 0.6, h: 0.3, fontSize: 10, color: "7F7F7F", align: "right" },
});

// ------------------------------------------------------------------ helpers
let SLIDE_NO = 0;
// A step slide. Returns the slide and the free content box {x, y, w, h}.
function step(n, title, { kf, how, why, who, notes } = {}) {
  const s = pres.addSlide({ masterName: "STEP", sectionTitle: n ? `${n}. ${STEPS[n - 1]}` : "Opening" });
  SLIDE_NO++;
  if (n) s.addText(`STEP ${n} OF ${STEPS.length} · ${STEPS[n - 1].toUpperCase()}`, { x: M, y: 0.3, w: 9, h: 0.3, fontSize: 11, bold: true, color: HEX.muted, charSpacing: 2, isTextBox: true, margin: 0, objectName: "step label" });
  s.addText(title, { placeholder: "title" });
  let top = 1.55;
  if (kf) {
    s.addShape(pres.shapes.RECTANGLE, { x: M, y: 1.4, w: W - 2 * M, h: 0.8, fill: { color: HEX.wash }, line: { color: HEX.wash }, objectName: "key finding box" });
    s.addText("KEY FINDING", { x: M + 0.3, y: 1.4, w: 2.0, h: 0.8, fontSize: 12, bold: true, color: HEX.accent, charSpacing: 2, valign: "middle", isTextBox: true, margin: 0 });
    s.addText(kf, { x: M + 2.3, y: 1.4, w: W - 2 * M - 2.6, h: 0.8, fontSize: 19, bold: true, color: HEX.accent, valign: "middle", isTextBox: true, margin: 0, objectName: "key finding" });
    top = 2.4;
  }
  let bottom = 6.9;
  if (how || why) {
    const cw = (W - 2 * M - 0.5) / 2;
    [["HOW", how], ["WHY", why]].forEach(([k, v], i) => v && s.addText([{ text: k + "   ", options: { bold: true, color: HEX.accent, fontSize: 11, charSpacing: 2 } },
      { text: v, options: { color: HEX.muted, fontSize: 13 } }], { x: M + i * (cw + 0.5), y: 6.25, w: cw, h: 0.6, valign: "top", isTextBox: true, margin: 0, objectName: k.toLowerCase() }));
    bottom = 6.1;
  }
  if (who) s.addText(who, { x: W - M - 3.6, y: H - 0.45, w: 2.8, h: 0.3, fontSize: 10, color: "7F7F7F", align: "right", isTextBox: true, margin: 0, objectName: "presenter" });
  if (notes) s.addNotes(notes);
  return { s, box: { x: M, y: top, w: W - 2 * M, h: bottom - top } };
}
// an image fitted and centred inside a box
function img(s, name, b, top = false) {
  const [pw, ph] = DATA.img[name];
  const r = Math.min(b.w / pw, b.h / ph);
  const iw = pw * r, ih = ph * r;
  s.addImage({ path: path.join(FIG, name + ".png"), x: b.x + (b.w - iw) / 2, y: top ? b.y : b.y + (b.h - ih) / 2, w: iw, h: ih, altText: name.replace(/_/g, " ") });
}
function stack(b, frac = 0.5, gap = 0.15) {
  const h1 = (b.h - gap) * frac;
  return [{ x: b.x, y: b.y, w: b.w, h: h1 }, { x: b.x, y: b.y + h1 + gap, w: b.w, h: b.h - h1 - gap }];
}
function split(b, frac = 0.5, gap = 0.35) {
  const w1 = (b.w - gap) * frac;
  return [{ x: b.x, y: b.y, w: w1, h: b.h }, { x: b.x + w1 + gap, y: b.y, w: b.w - w1 - gap, h: b.h }];
}
// A block panel: a header bar, the content box, and an optional takeaway line in a dashed box underneath.
function panel(s, b, title, note) {
  s.addShape(pres.shapes.RECTANGLE, { x: b.x, y: b.y, w: b.w, h: 0.38, fill: { color: HEX.accent }, line: { color: HEX.accent }, objectName: "panel header" });
  s.addText(title, { x: b.x, y: b.y, w: b.w, h: 0.38, fontSize: 14, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: "panel title" });
  let h = b.h - 0.5;
  if (note) {
    s.addText(note, { x: b.x, y: b.y + b.h - 0.6, w: b.w, h: 0.6, fontSize: 13, color: HEX.ink, align: "center", valign: "middle", isTextBox: true, margin: 4,
      line: { color: HEX.accent, width: 1, dashType: "dash" }, objectName: "panel takeaway" });
    h -= 0.72;
  }
  return { x: b.x, y: b.y + 0.5, w: b.w, h };
}
// A panel holding one chart image, with the takeaway placed right under the image.
function imgPanel(s, b, title, name, note, noteY) {
  const inner = panel(s, b, title);
  const [pw, ph] = DATA.img[name];
  const r = Math.min(inner.w / pw, (inner.h - (note ? 0.75 : 0)) / ph);
  const iw = pw * r, ih = ph * r;
  s.addImage({ path: path.join(FIG, name + ".png"), x: inner.x + (inner.w - iw) / 2, y: inner.y, w: iw, h: ih, altText: name.replace(/_/g, " ") });
  if (note) s.addText(note, { x: b.x, y: noteY || inner.y + ih + 0.15, w: b.w, h: 0.6, fontSize: 13, color: HEX.ink, align: "center", valign: "middle", isTextBox: true, margin: 4,
    line: { color: HEX.accent, width: 1, dashType: "dash" }, objectName: "panel takeaway" });
}
// Two image panels side by side, with both takeaways on one line under the taller image.
function imgPair(s, box, left, right) {
  const halves = split(box, 0.5, 0.35);
  const bottoms = [left, right].map(([, name], i) => {
    const b = halves[i], [pw, ph] = DATA.img[name];
    const r = Math.min(b.w / pw, (b.h - 0.5 - 0.75) / ph);
    return b.y + 0.5 + ph * r;
  });
  const y = Math.max(...bottoms) + 0.15;
  [left, right].forEach(([title, name, note], i) => imgPanel(s, halves[i], title, name, note, y));
}
// A plain finance table: rule under the header, hairlines between rows, highlighted rows in a pale wash.
function table(s, rows, { x, y, w, colW, hl = [], red = [], size = 14, rowH = 0.42, align, name = "table" }) {
  const data = rows.map((r, i) => r.map((c, j) => ({
    text: String(c),
    options: {
      bold: i === 0 || hl.includes(i),
      color: i === 0 ? HEX.muted : (red.includes(i) ? HEX.red : (hl.includes(i) ? HEX.accent : HEX.ink)),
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
const L = n => Array(n).fill("left");
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", catAxisLabelColor: "444444", valAxisLabelColor: "6B6B6B", catAxisLabelFontSize: 13, valAxisLabelFontSize: 11,
  dataLabelFontSize: 13, dataLabelColor: "1A1A1A", valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" }, legendFontSize: 13,
  titleColor: "1A1A1A", titleFontSize: 14 };
const T = DATA.test, E = DATA.filter_effect, D = DATA.diag, V = DATA.variants, MT = DATA.multiple_testing, X = DATA.exits, MO = DATA.models;
const pct = v => (v > 0 ? "+" : "") + v.toFixed(2) + "%";
const usd = v => (v < 0 ? "-$" : "+$") + Math.abs(v).toFixed(2);
const PCT2 = "+0.00\"%\";-0.00\"%\";0.00\"%\"", PCT1 = "+0.0\"%\";-0.0\"%\";0.0\"%\"";

// ================================================================== opening
pres.addSection({ title: "Opening" });
let s = pres.addSlide({ masterName: "COVER", sectionTitle: "Opening" });
SLIDE_NO++;
s.addText("Can machine learning tell which ETF pairs trades are worth taking?", { placeholder: "title" });
s.addText([
  { text: "ML-Assisted Statistical ETF Pairs Arbitrage", options: { breakLine: true, bold: true, color: HEX.accent } },
  { text: "Lincoln You (Tech Lead) · He Qingya · Muhammad Syahid", options: { breakLine: true } },
  { text: "NUS Fintech Society ML/AI Capstone · December 2026", options: { color: HEX.muted } },
], { placeholder: "body" });
s.addNotes("LINCOLN (0:20). Good afternoon. We built a statistical-arbitrage system on 100 US ETFs to answer one question: once you pay realistic costs, can machine learning tell you which pairs trades are worth taking? We'll walk you through it in the order we built it, step by step, and show the evidence at each step.");

let r = step(0, "Our approach in 11 steps", { who: "Lincoln",
  notes: "LINCOLN (0:30). This is the route for the next 18 minutes. Each step is something we did, how we did it and why, and what it showed. Steps 3 and 4 are Syahid's, 7 and 8 are Qingya's, and the demo is Syahid's. The short answer, which we'll earn step by step: our pairs have a small real edge before costs, costs eat it, and the ML filter did not add skill." });
table(r.s, [["Step", "What we did", "Question it answers"],
  ["1", "Problem and goal", "What trade are we automating?"],
  ["2", "Data and safeguards", "Can we trust the numbers?"],
  ["3", "Grouping similar ETFs (PCA + OPTICS)", "Which ETFs belong together?"],
  ["4", "Pair selection (cointegration screen)", "Which pairs are worth trading?"],
  ["5", "Trading rules and backtester", "How exactly do we trade, and at what cost?"],
  ["6", "Baseline backtest", "How good is it before any ML?"],
  ["7", "ML trade filter (XGBoost)", "Can ML skip the bad trades?"],
  ["8", "Final test", "Does it hold on sealed 2024-26 data?"],
  ["9", "Diagnose and optimise", "Where does the money go, and what fixes it?"],
  ["10", "Live demo", "What does the system look like?"],
  ["11", "Learnings and next steps", "What would we do with more time?"]],
  { x: M, y: 1.5, w: W - 2 * M, colW: [0.8, 5.0, W - 2 * M - 5.8], size: 14, rowH: 0.42, align: L(3), name: "roadmap table" });

// ================================================================== 1. problem and goal
pres.addSection({ title: "1. Problem and goal" });
r = step(1, "The trade we automate", { who: "Lincoln",
  kf: "When two ETFs that move together drift apart, we bet that the gap closes",
  how: "Fit the normal gap on 12 months, then buy the cheap leg and short the rich one when it stretches",
  why: "Long one, short the other cancels most market moves, so profit comes from the gap closing",
  notes: "LINCOLN (0:40). XLE and XOP are two oil ETFs. In the formation year, shaded grey, we fit the line between their log prices and measure the usual size of the gap. Then we only watch the z-score of that gap. Past plus or minus 2 we enter: buy the cheap one, short the expensive one, 1,000 dollars each. When the gap closes we exit. Our question is whether ML can tell which of these signals are worth taking after costs." });
img(r.s, "02_example_pair_XLE_XOP", r.box);

r = step(1, "How the system fits together", { who: "Lincoln",
  notes: "LINCOLN (0:20). This is the whole pipeline, and the order of the talk. Each phase reads the saved output of the one before, so every number traces back to one frozen dataset. The final test ran exactly once. Anything after it is labelled research on train and validation years only." });
img(r.s, "00_pipeline", { x: M, y: 1.6, w: W - 2 * M, h: 4.9 });

// ================================================================== 2. data and safeguards
pres.addSection({ title: "2. Data and safeguards" });
r = step(2, "ETF universe", { who: "Lincoln",
  kf: "100 liquid US ETFs in five groups give us many related pairs to test",
  how: "Daily prices from Yahoo Finance, 2011 to 4 Dec 2026, plus VIX, downloaded once and frozen",
  why: "Related ETFs (sectors, countries, bonds, commodities) are where real pairs live",
  notes: "LINCOLN (0:20). The universe is 100 liquid ETFs: 34 sector, 26 country, 16 broad market, 14 bond and 10 commodity funds. We downloaded the data once and froze it in the repo, so all three of us worked from identical numbers. Between 94 and 100 are usable in each window, because some funds launched later." });
img(r.s, "01_universe", r.box);

r = step(2, "Rolling windows", { who: "Lincoln",
  kf: "Pairs are re-picked every 6 months, and the 2024-26 test stayed sealed until one final run",
  notes: "LINCOLN (0:25). We cut history into 30 rolling windows: 12 months to fit pairs, then 6 months to trade them with everything locked, then roll forward 6 months. 18 windows train, 6 validate, 6 are the sealed test. Relationships change, so we re-pick pairs every window." });
{
  const [a, b] = split(r.box, 0.66);
  img(r.s, "01_windows", a);
  table(r.s, [["Split", "Windows", "Trading years"], ["Train", "18", "2012-20"], ["Validation", "6", "2021-23"], ["Test (sealed)", "6", "2024-26"]],
    { x: b.x, y: b.y + 0.3, w: b.w, colW: [1.6, 1.1, b.w - 2.7], size: 15, rowH: 0.5, hl: [3], name: "split table" });
}

r = step(2, "Safeguards against fooling ourselves", { who: "Lincoln",
  kf: "Every result uses only data the strategy could have seen on that day",
  notes: "LINCOLN (0:35). Look-ahead bias and leakage are the most common way backtests fool themselves, and the brief asks for results you can trust. This is what could go wrong and how we stopped it. Each of the seven leakage checks is an automatic test that runs on every change, and all seven pass. The one we could not fix is survivorship bias: funds that closed are missing from Yahoo, so we disclose it." });
table(r.s, [["What could go wrong", "How we prevented it", "Checked by", "Result"],
  ["Look-ahead bias", "Pairs fitted on the formation year only; trading starts after it", "Leakage tests 1, 2", "Pass"],
  ["Trading on today's close", "Signal at the close, trade at the next day's open", "Leakage test 3", "Pass"],
  ["Future data in ML features", "Features use only data up to the signal close", "Leakage tests 4, 5", "Pass"],
  ["Label leakage at the cut-off", "Training signals whose outcome runs past the cut-off are dropped", "Leakage test 6", "Pass"],
  ["Tuning on the test", "Test sealed; model frozen and hashed before one final run", "Leakage test 7", "Pass"],
  ["Data changing mid-project", "Prices downloaded once and frozen in the repo", "Stored in git", "Pass"],
  ["Survivorship bias", "Not fixed: closed ETFs are missing from the data", "Disclosed", "Limitation"]],
  { x: M, y: r.box.y + 0.1, w: W - 2 * M, colW: [2.7, 5.6, 2.1, W - 2 * M - 10.4], size: 14, rowH: 0.48, red: [7], align: L(4), name: "safeguards table" });

// ================================================================== 3. grouping
pres.addSection({ title: "3. Grouping similar ETFs" });
r = step(3, "Returns, not prices", { who: "Syahid",
  kf: "Prices wander, but daily returns show which ETFs really move together",
  how: "Standardise each ETF's daily returns in the formation year",
  why: "Two trending prices look related even when they are not; returns remove the trend",
  notes: "SYAHID (0:20). To group ETFs we compare how they move day to day, not their price levels. Two prices that both trend up look related even when they aren't. Daily returns remove the trend. XLE and XOP move together with a correlation of 0.95." });
img(r.s, "01_prices_vs_returns", r.box);

r = step(3, "PCA fingerprints", { who: "Syahid",
  kf: "Five hidden factors explain about 77% of daily moves, so five numbers describe each ETF",
  notes: "SYAHID (0:20). PCA finds the few hidden themes behind all 100 ETFs, things like the overall market, rates and oil. Five of them explain about 77% of daily movement in every window. Each ETF's loading on those five themes is its fingerprint." });
img(r.s, "02_pca_variance", r.box);

r = step(3, "OPTICS clusters", { who: "Syahid",
  kf: "The groups make economic sense: bonds, energy, precious metals and banks cluster together",
  notes: "SYAHID (0:30). OPTICS groups ETFs whose fingerprints sit close together, and leaves loners out. This is the first window. It's what a person would draw by hand: the bond funds, the energy funds, gold and silver, US banks. Grey ETFs fit no group and are never paired. The right panel zooms into the crowded stock ETFs." });
img(r.s, "02_cluster_map_W01", r.box);

r = step(3, "Choosing the clustering method", { who: "Syahid",
  kf: "OPTICS gave the tightest groups with the fewest tests, so we used it",
  notes: "SYAHID (0:20, skip if running long). We compared OPTICS with DBSCAN and k-means, choosing on training windows only. OPTICS needs about 158 tests a window against 542 and 641, with the tightest groups. One surprise: clustering barely changes the pass rate, 9.4% against 8.2% for all pairs. Its value is throwing out nonsense candidates." });
img(r.s, "02_clusterer_comparison", r.box);

// ================================================================== 4. pair selection
pres.addSection({ title: "4. Pair selection" });
r = step(4, "Why cluster first", { who: "Syahid",
  kf: "Testing every pair lets about 240 fluke pairs through each window; clustering cuts that to about 8",
  how: "Run the cointegration test only on pairs inside the same OPTICS cluster",
  why: "At a 5% bar, 1 in 20 unrelated pairs passes by luck",
  notes: "SYAHID (0:35). The core problem is multiple testing. With 100 ETFs there are about 4,800 possible pairs. Test them all at a 5% bar and about 240 pass by luck, things like long-term bonds against oil drillers. Clustering first means about 154 tests, so only about 8 lucky passes are expected." });
{
  const [a, b] = split(r.box, 0.5, 0.6);
  r.s.addChart(pres.charts.BAR, [{ name: "Pairs per window", labels: ["Pass the screen", "Expected by luck (5%)"], values: [MT.coint[1], MT.coint[2]] }],
    { ...a, barDir: "col", chartColors: [HEX.grey, HEX.light], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0", valAxisHidden: true,
      showLegend: false, showTitle: true, title: `Every pair tested: ${MT.coint[0].toLocaleString("en-US")} tests per window`, ...chartText, valGridLine: { style: "none" }, barGapWidthPct: 60, objectName: "coint-only tests chart" });
  r.s.addChart(pres.charts.BAR, [{ name: "Pairs per window", labels: ["Pass the screen", "Expected by luck (5%)"], values: [MT.ml[1], MT.ml[2]] }],
    { ...b, barDir: "col", chartColors: [HEX.accent, HEX.tint], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0", valAxisHidden: true,
      showLegend: false, showTitle: true, title: `Same cluster only: ${MT.ml[0]} tests per window`, ...chartText, valGridLine: { style: "none" }, barGapWidthPct: 60, objectName: "cluster tests chart" });
}

r = step(4, "The four-rule screen", { who: "Syahid",
  kf: "About 15 pairs per window pass all four rules",
  notes: "SYAHID (0:30). Inside clusters, a pair must pass four rules: Engle-Granger cointegration at p below 0.05, a half-life between 1 and 60 days so the gap closes in a useful time, at least 12 crossings of the mean, and a positive hedge ratio. On average 158 candidates become about 15 pairs per window." });
{
  const [a, b] = split(r.box, 0.62, 0.5);
  const F = DATA.funnel;
  r.s.addChart(pres.charts.BAR, [{ name: "Pairs per window", labels: F.map(f => f[0].replace("Beta positive = kept", "Beta above 0 (kept)")), values: F.map(f => f[1]) }], {
    ...a, barDir: "bar", catAxisOrientation: "maxMin", valAxisLogScaleBase: 10, valAxisMinVal: 1, valAxisMaxVal: 10000, valAxisHidden: true,
    chartColors: [HEX.light, HEX.accent, HEX.accent, HEX.accent, HEX.accent, HEX.accent], barGapWidthPct: 45,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0", showLegend: false, ...chartText, valGridLine: { style: "none" }, objectName: "funnel chart" });
  table(r.s, [["Rule", "Pass if"], ["Engle-Granger test", "p < 0.05"], ["Half-life", "1 to 60 days"], ["Mean crossings", "12 or more"], ["Hedge ratio (beta)", "above 0"]],
    { x: b.x, y: b.y + 0.4, w: b.w, colW: [2.4, b.w - 2.4], size: 15, rowH: 0.52, align: L(2), name: "screen table" });
}

r = step(4, "Rejecting opposite-moving pairs", { who: "Syahid",
  kf: "One in five cointegration-only pairs had a negative beta: a doubled bet, not a hedge",
  notes: "SYAHID (0:20, skip if running long). We added the positive-beta rule ourselves. Testing every pair let through 'pairs' that move in opposite directions, so long one and short the other doubles the market bet. The rule made returns slightly worse, and we kept it anyway, because without it the strategy isn't market-neutral." });
img(r.s, "02_beta_distribution", r.box);

// ================================================================== 5. trading rules and backtester
pres.addSection({ title: "5. Trading rules and backtester" });
r = step(5, "Trading rules and costs", { who: "Lincoln",
  how: "One shared backtester replays every strategy with the same rules and costs",
  why: "Differences between strategies then come from the strategy, not the code",
  notes: "LINCOLN (0:35). These are the seven locked rules, set in one config file before any results. Enter past z of 2, exit at 0.5, stop at 3.5, time out after 20 days, 1,000 dollars each side, signal at the close and trade at the next open. On the right, the costs: 0.05% per leg each trade plus 1% a year to borrow the short, and we stress-test at 2x and 4x." });
{
  const [a, b] = split(r.box, 0.5, 0.6);
  table(r.s, [["Rule", "Setting"], ["Enter", "|z| above 2"], ["Exit", "|z| back to 0.5"], ["Stop", "|z| beyond 3.5"], ["Time out", "20 trading days"],
    ["Size", "$1,000 long, $1,000 short"], ["Timing", "Signal at close, trade next open"]],
    { x: a.x, y: a.y + 0.1, w: a.w, colW: [1.6, a.w - 1.6], size: 15, rowH: 0.55, align: L(2), name: "rules table" });
  table(r.s, [["Cost or limit", "Value"], ["Fee per leg, each trade", "0.05%"], ["Borrow on the short leg", "1% a year"], ["Cost stress tests", "2x and 4x"],
    ["Slots", "10 x $1,000 a side"], ["Max positions per ETF", "2"], ["After a stop", "Pair blocked for the window"]],
    { x: b.x, y: b.y + 0.1, w: b.w, colW: [2.7, b.w - 2.7], size: 15, rowH: 0.55, name: "cost table" });
}

r = step(5, "Two real trades", { who: "Lincoln",
  kf: "A converged trade nets about $17, but one stop can wipe out three convergences",
  notes: "LINCOLN (0:40). Two real trades through the same engine. On the left, IJR and MDY: the signal fires at the close when z crosses 2, we enter at the next open, the gap closes eight days later and we exit at the next open. Gross 19 dollars, about 2.30 in fees and borrow, net 17. On the right, the other side of the coin: EWH and MCHI in window 14 converged three times, then the gap kept widening and hit the stop, which wiped out all three gains. Stops are what make this strategy hard." });
imgPair(r.s, r.box, ["A trade that converged: IJR / MDY, 2015", "03_annotated_trade", "Gross $19.43, fees and borrow $2.29, net $17.13"], ["A pair that broke: EWH / MCHI, window 14", "A9_phase6_example_pair", "Three small wins, then one stop at |z| 3.5 erased them"]);

// ================================================================== 6. baseline backtest
pres.addSection({ title: "6. Baseline backtest" });
r = step(6, "Before any ML", { who: "Lincoln",
  kf: "Our pairs beat both textbook baselines, but nothing beat cash on validation",
  how: "Backtest our pairs against cointegration-only, distance and cash on train and validation",
  why: "The brief asks us to beat simpler baselines, and ML needs a target to improve on",
  notes: "LINCOLN (0:35). Before any machine learning, our cluster pairs made 3.4% on training years, while cointegration-only lost 10.7% and distance lost 19.6%. But on validation even ours lost 1%, and nothing beat cash. We left the distance baseline exactly as the textbook describes it. Quietly improving the method you're trying to beat makes the comparison meaningless." });
{
  const [a, b] = stack(r.box, 0.7);
  img(r.s, "03_equity_train_val", a);
  const tw = 9.0;
  table(r.s, [["Total return", "Our pairs", "Coint only", "Distance", "Cash"], ["Train 2012-20", "+3.4%", "-10.7%", "-19.6%", "0.0%"], ["Validation 2021-23", "-1.0%", "-22.8%", "-3.9%", "0.0%"]],
    { x: b.x + (b.w - tw) / 2, y: b.y, w: tw, colW: [2.6, 1.6, 1.6, 1.6, 1.6], size: 13, rowH: 0.36, name: "baseline table" });
}

r = step(6, "How trades end", { who: "Lincoln",
  kf: "Only about 1 in 4 trades converge and about a third hit the stop",
  notes: "LINCOLN (0:20). On the left, how trades end for each strategy. On the right, the same thing as the label the ML model learns: only about one signal in four converges. That gave the ML filter its job: skip the signals that won't converge." });
{
  const [a, b] = stack(r.box, 0.5);
  img(r.s, "03_exit_reasons", a);
  img(r.s, "04_label_balance", b);
}

r = step(6, "Sensitivity to costs", { who: "Lincoln",
  kf: "At double costs every strategy loses money, in both periods",
  notes: "LINCOLN (0:15, skip if running long). Costs matter more than anything else here. At 2x costs our pairs go from plus 3.4% to minus 6.9% on training years. Keep that in mind for step 9." });
img(r.s, "03_cost_stress_train_val", r.box);

// ================================================================== 7. ML filter
pres.addSection({ title: "7. ML trade filter" });
r = step(7, "Models we tried", { who: "Qingya",
  kf: "Only the XGBoost models made money on validation; every logistic regression lost",
  how: "Label each signal 'converges or not', 10 features known at the signal close, train on 2012-20",
  why: "Pick the model and threshold by after-cost Sharpe on 2021-23, with at least 20 trades",
  notes: "QINGYA (0:40). For each signal I built ten features using only data up to that day's close, like the z-score, half-life, correlation, VIX and days into the window. The label is whether the gap converged before a stop or timeout. I trained three logistic regressions and two XGBoost models on 2012 to 2020. On validation, at each model's best threshold with at least 20 trades, every logistic regression lost money and both XGBoost models made a little. We picked XGBoost depth 3." });
{
  const order = ["logistic_C0.1", "logistic_C1.0", "logistic_C10.0", "xgboost_depth2", "xgboost_depth3"];
  const names = ["Logistic C=0.1", "Logistic C=1", "Logistic C=10", "XGBoost depth 2", "XGBoost depth 3"];
  const [a, b] = split(r.box, 0.55, 0.5);
  r.s.addChart(pres.charts.BAR, [{ name: "Validation return", labels: names, values: order.map(k => MO[k][1]) }], {
    ...a, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [HEX.grey, HEX.grey, HEX.grey, HEX.tint, HEX.accent], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: PCT2, valAxisHidden: true, valAxisMinVal: -2.2, valAxisMaxVal: 1.4, showLegend: false, showTitle: true, title: "Validation return, 2021-23, best threshold with 20+ trades",
    ...chartText, valGridLine: { style: "none" }, catAxisLabelPos: "low", barGapWidthPct: 50, objectName: "models chart" });
  table(r.s, [["Model", "Sharpe", "Trades"], ...order.map((k, i) => [names[i], MO[k][0].toFixed(2), MO[k][2]])],
    { x: b.x, y: b.y + 0.25, w: b.w, colW: [2.4, 1.2, b.w - 3.6], size: 14, rowH: 0.5, hl: [5], name: "models table" });
}

r = step(7, "Picking the threshold", { who: "Qingya",
  kf: "A 20-trade minimum, set before any results, stopped us picking a 4-trade fluke",
  notes: "QINGYA (0:30). Each model gives a probability; we only trade above a threshold. The left chart is validation Sharpe by threshold, the right is how many trades that leaves. The highest Sharpe was a model with just four trades, which is luck. Our rule from before any results said at least 20 trades, so we chose XGBoost depth 3 at 0.30: plus 0.70% on validation, 27 trades. Then we froze everything before the test." });
img(r.s, "04_threshold_sweep", r.box);

r = step(7, "With and without the filter", { who: "Qingya",
  kf: "The model showed no real skill: it helped only because it traded less",
  notes: "QINGYA (0:35). This is the before and after. Without the filter our pairs lost 1% on validation and 7.4% on the final test. With it, plus 0.7% and minus 1.7%. But the fair comparison is a random filter that takes the same number of trades. On validation random filters averaged plus 0.66%, the same as the model. On the test they averaged minus 0.8%, better than the model. So the gain came from trading less, not from picking better trades." });
{
  const cats = ["Validation 2021-23", "Final test 2024-26"];
  r.s.addChart(pres.charts.BAR, [
    { name: `No filter (${E.val.nofilter[1]} / ${E.test.nofilter[1]} trades)`, labels: cats, values: [E.val.nofilter[0], E.test.nofilter[0]] },
    { name: "Random filter, same trade count", labels: cats, values: [E.val.random[0], E.test.random[0]] },
    { name: `ML filter (${E.val.ml[1]} / ${E.test.ml[1]} trades)`, labels: cats, values: [E.val.ml[0], E.test.ml[0]] },
  ], { x: M + 0.6, y: r.box.y, w: r.box.w - 1.2, h: r.box.h, barDir: "col", barGrouping: "clustered", chartColors: [HEX.light, HEX.grey, HEX.accent], barGapWidthPct: 70,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: PCT2, valAxisLabelFormatCode: "0\"%\"", valAxisMinVal: -10, valAxisMaxVal: 2, valAxisMajorUnit: 2,
    catAxisLabelPos: "low", showLegend: true, legendPos: "t", ...chartText, objectName: "filter chart" });
}

r = step(7, "Is it skill or luck?", { who: "Qingya",
  kf: "Accuracy fell from AUC 0.88 on training years to 0.51 on the test: a coin flip",
  notes: "QINGYA (0:35). On the left, 200 random filters with the same trade count. On validation 48% beat the model; on the test 72% did. On the right, the ROC curves: 0.88 on training years, 0.58 on validation, 0.51 on the test. The model memorised noise in the training years." });
{
  const [a, b] = split(r.box, 0.67, 0.25);
  img(r.s, "04_random_filters", a);
  img(r.s, "04_roc_curves", b);
}

r = step(7, "What the model used", { who: "Qingya",
  kf: "Its top drivers were days into the window and spread size: influence, not proof of an edge",
  notes: "QINGYA (0:20). SHAP shows how much each feature moved the model's prediction. Left, the average influence on validation and test; right, every test signal. Days since the window started, spread size, correlation and half-life matter most. That tells us what the model used, not that it had an edge." });
{
  const [a, b] = split(r.box, 0.64, 0.25);
  img(r.s, "04_shap_importance", a);
  img(r.s, "A3_shap_distribution_test", b);
}

// ================================================================== 8. final test
pres.addSection({ title: "8. Final test" });
r = step(8, "Final test results", { who: "Qingya",
  kf: "Run once on sealed 2024-26 data: the filter lost 1.68%, and the only winner fails at double costs",
  how: "Frozen config, model, threshold and features; one run on 2024 to 4 Dec 2026",
  why: "Validation was used to choose the model, so only an untouched test is fair",
  notes: "QINGYA (0:55). This is the one final test, run once with the frozen model. On the left, normal costs: our filter lost 1.68% and cash made zero. Cointegration-only made plus 1.55%, the only positive number. On the right, the same test at higher costs. Cointegration-only trades about 650 times on mostly fluke pairs, so doubling costs takes it to minus 14% and 4x to minus 46%. Our filter only trades 31 times, so it is the least sensitive, but it is negative at every cost level. We did not retrain or retune after seeing this." });
{
  const [a, b] = split(r.box, 0.5, 0.35);
  const ia = panel(r.s, a, "At normal costs (1x)");
  const lab = ["Cointegration only", "Cash", "200 random filters (avg)", "ML filter (ours)", "Distance (textbook)", "Our pairs, no filter"];
  r.s.addChart(pres.charts.BAR, [{ name: "Final test return, 1x costs (%)", labels: lab,
    values: [T.coint[0], 0, DATA.random_test, T.ml_filtered[0], T.distance[0], T.ml_nofilter[0]] }], {
    ...ia, barDir: "bar", chartColors: [HEX.grey, HEX.grey, HEX.grey, HEX.accent, HEX.grey, HEX.tint], barGapWidthPct: 45,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: PCT2, valAxisHidden: true, showLegend: false, catAxisOrientation: "maxMin", catAxisLabelPos: "low",
    valAxisMinVal: -10, valAxisMaxVal: 3, ...chartText, catAxisLabelFontSize: 12, dataLabelFontSize: 12, valGridLine: { style: "none" }, objectName: "final test chart" });
  const ib = panel(r.s, b, "At 1x, 2x and 4x costs");
  const cats = ["1x costs", "2x costs", "4x costs"];
  r.s.addChart(pres.charts.BAR, [
    { name: "ML filter (ours)", labels: cats, values: T.ml_filtered },
    { name: "Cointegration only", labels: cats, values: T.coint },
    { name: "Our pairs, no filter", labels: cats, values: T.ml_nofilter },
    { name: "Distance", labels: cats, values: T.distance },
  ], { ...ib, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent, HEX.darkGrey, HEX.tint, HEX.light], showValue: false,
    valAxisLabelFormatCode: "0\"%\"", valAxisMinVal: -50, valAxisMaxVal: 5, catAxisLabelPos: "low", showLegend: true, legendPos: "r", legendFontSize: 11,
    ...chartText, catAxisLabelFontSize: 12, objectName: "test cost stress chart" });
}

r = step(8, "The test over time", { who: "Qingya",
  kf: "The filter lost slowly, with a 3% worst drawdown, and no strategy made money in all three years",
  notes: "QINGYA (0:25, skip if running long). The same test over time. On the left, the paths: the filter, in blue, barely trades, so it moves little, with a worst drawdown of 3%. Cointegration-only swings by 10% or more. On the right, by calendar year: cointegration-only made money in 2024 and 2025, then gave it back in 2026. Nothing was positive every year." });
imgPair(r.s, r.box, ["Equity and drawdown", "05_test_equity_drawdown", "Ours: small, slow losses. Cointegration only: large swings"], ["Return by calendar year", "05_test_by_year", "Cointegration only's 2024-25 gains reversed in 2026"]);

r = step(8, "Is any of it more than luck?", { who: "Qingya",
  kf: "No strategy's return is significantly above zero in any period",
  notes: "QINGYA (0:25). Sharpe tells you how good a return is; the t-stat tells you whether to believe it. We used Newey-West because one trade lasts up to 20 days, so neighbouring days are linked. The largest t-stat anywhere is 0.62. The only significant result is negative: distance, which pays fees on near-twins. We aren't hiding a winner. There isn't one." });
{
  const [a, b] = split(r.box, 0.72, 0.35);
  img(r.s, "05_t_stats", a);
  table(r.s, [["Newey-West t-stat", "Value"], ["Largest anywhere", "0.62"], ["ML filter, test", "-0.90"], ["ML filter, p-value", "0.37"], ["Distance, test", "-7.6"]],
    { x: b.x, y: b.y + 0.3, w: b.w, colW: [2.1, b.w - 2.1], size: 14, rowH: 0.52, hl: [2], name: "t-stat table" });
}

// ================================================================== 9. diagnose and optimise
pres.addSection({ title: "9. Diagnose and optimise" });
r = step(9, "Where the edge dies", { who: "Lincoln",
  kf: `A $2-5 edge per trade meets about $2.50 of costs, and ${X.stop[0]} stops outweigh ${X.converge[0]} convergences`,
  how: "Replay every 2012-23 signal on its own and split each trade into gross profit, fees and borrow",
  why: "Before fixing anything, find out where the money goes (train and validation only)",
  notes: `LINCOLN (0:55). Before trying to fix anything, we asked where the money goes, using only train and validation years. On the left: our cluster pairs do have an edge, about 2 dollars a trade in training and 5 in validation, before costs. The baselines have almost none. Costs take about 2.50 a trade, so the edge and the fees are the same size and the fees decide which way it goes. On the right, the same signals grouped by how they ended. Convergences earn about ${X.converge[2]} dollars each, stops lose about ${Math.abs(X.stop[2])}, and there are more stops. Timeouts roughly break even. So the strategy lives or dies on avoiding stops.` });
{
  const [a, b] = split(r.box, 0.5, 0.35);
  imgPanel(r.s, a, "Profit per trade, before and after costs", "06_gross_vs_net");
  const ib = panel(r.s, b, "Total net profit by how trades ended");
  r.s.addChart(pres.charts.BAR, [{ name: "Total net USD", labels: ["Converge", "Stop", "Timeout", "Window end"].map((l, i) => `${l} (${X[["converge", "stop", "timeout", "window_end"][i]][0]})`),
    values: ["converge", "stop", "timeout", "window_end"].map(k => X[k][1]) }], {
    ...ib, barDir: "col", chartColors: [HEX.accent, HEX.red, HEX.grey, HEX.light], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "\"$\"#,##0;-\"$\"#,##0", valAxisLabelFormatCode: "\"$\"#,##0;-\"$\"#,##0", showLegend: false,
    ...chartText, catAxisLabelFontSize: 12, dataLabelFontSize: 12, catAxisLabelPos: "low", barGapWidthPct: 60, objectName: "exits chart" });
}

r = step(9, "Gap size against fees", { who: "Lincoln",
  kf: "Small gaps lose money and gaps over 10x the fee make money, in both periods",
  notes: "LINCOLN (0:25). Most ways of slicing the data flip sign between train and validation, which means they're noise. This one doesn't. Trades whose expected gap is under five times the fee lose money in both periods. Trades over ten times the fee make money in both. That gave us one clear idea: only enter when the gap can pay for itself." });
img(r.s, "06_net_by_gap", r.box);

r = step(9, "Tuning the trading rules", { who: "Lincoln",
  kf: "No setting of entry, stop, exit or timeout is good in both train and validation",
  notes: "LINCOLN (0:20, skip if running long). We tried every combination of entry and stop on the left, and exit and timeout on the right. The black box is our frozen rule. Cells that look green on training years turn yellow or red on validation, so retuning would only overfit. That is why we kept the frozen rules and looked for a structural fix instead." });
imgPair(r.s, r.box, ["Entry and stop: train | validation", "06_grid_entry_stop", "Green on train turns yellow or red on validation"], ["Exit and timeout: train | validation", "A1_grid_exit_timeout", "The training winners don't survive validation"]);

r = step(9, "87 configurations, picked on train", { who: "Lincoln",
  kf: "Ideas that shine on training years mostly land near zero on validation",
  notes: "LINCOLN (0:25). In total we tried 87 configurations, picked by a rule fixed in advance using training years only, then checked on validation. Each dot is an idea, by return on the left and Sharpe on the right. The ones that look great on train mostly land near zero on validation: a weak edge plus overfitting. After deflating the Sharpe for 87 tries we get 0.19; convincing would be 0.95." });
{
  const [a, b] = split(r.box, 0.5);
  img(r.s, "06_variants_train_vs_val", a);
  img(r.s, "A2_variants_sharpe_train_vs_val", b);
}

r = step(9, "What helped and what hurt", { who: "Lincoln",
  kf: "Cost-aware entry helped most; the textbook hedging upgrades made things worse",
  notes: "LINCOLN (0:30). The ideas that matter, on validation. Cost-aware entry, only trading gaps worth 10x the fee, cut the loss at 1x and almost removed it at 2x. Skipping high-VIX days and different-group pairs looked positive but on few trades. Beta-weighted legs and a Kalman hedge ratio made things worse: a one-year beta is noisy and the Kalman filter chases noise." });
{
  const keys = ["frozen", "gap10", "vix25", "diffgroup", "beta", "kalman"];
  const names = ["Frozen rules", "Cost-aware entry (10x fee)", "Skip VIX above 25", "Different-group pairs", "Beta-weighted legs", "Kalman hedge ratio"];
  r.s.addChart(pres.charts.BAR, [
    { name: "Validation, 1x costs", labels: names, values: keys.map(k => V[k][2]) },
    { name: "Validation, 2x costs", labels: names, values: keys.map(k => V[k][3]) },
  ], { x: M + 0.4, y: r.box.y, w: r.box.w - 0.8, h: r.box.h, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent, HEX.tint], showValue: true,
    dataLabelPosition: "outEnd", dataLabelFormatCode: PCT1, valAxisLabelFormatCode: "0\"%\"", valAxisMinVal: -20, valAxisMaxVal: 5, catAxisLabelPos: "low",
    showLegend: true, legendPos: "t", ...chartText, dataLabelFontSize: 11, catAxisLabelFontSize: 12, objectName: "variants chart" });
}

r = step(9, "Cost-aware entry across all periods", { who: "Lincoln",
  kf: "It loses less in every period, but after 2020 it still doesn't beat cash",
  notes: "LINCOLN (0:30). The pick, cost-aware entry, against the frozen rules in all three periods. We committed the pick to git, then took one labelled second look at 2024-26. It's not a clean test, because we'd already seen those years. It lost 6.1% instead of 7.4%, and at double costs 5.3% instead of 11.6%. So we kept the official build frozen and present this as our lead future work." });
{
  const [a, b] = split(r.box, 0.5, 0.5);
  const cats = ["Train 2012-20", "Validation 2021-23", "2024-26 second look"];
  const mk = (bx, i, title) => r.s.addChart(pres.charts.BAR, [
    { name: "Frozen rules", labels: cats, values: [V.frozen[i], V.frozen[i + 2], Math.round(T.ml_nofilter[i] * 10) / 10] },
    { name: "Cost-aware entry", labels: cats, values: [V.gap10[i], V.gap10[i + 2], DATA.second[i]] },
  ], { ...bx, barDir: "col", barGrouping: "clustered", chartColors: [HEX.grey, HEX.accent], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: PCT1,
    valAxisLabelFormatCode: "0\"%\"", valAxisMinVal: -15, valAxisMaxVal: 15, valAxisMajorUnit: 5, catAxisLabelPos: "low", showLegend: true, legendPos: "b", showTitle: true, title,
    ...chartText, catAxisLabelFontSize: 11, dataLabelFontSize: 11, objectName: "research summary chart" });
  mk(a, 0, "Normal costs (1x)");
  mk(b, 1, "Double costs (2x)");
}

// ================================================================== 10. demo
pres.addSection({ title: "10. Live demo" });
r = step(10, "Live demo", { who: "Syahid",
  notes: "SYAHID (2:00). Open the app (wake it 10 minutes early). 1) Overview: point at the headline. 2) ETF universe map: window W01, OPTICS; grey dots fit no group. 3) Pair explorer: validation window W19, EEM / IEMG. Show the entry, exit and stop lines and the trade markers. It passed every test, then broke apart in spring 2021 and hit the stop. 4) Backtest vs baselines: final test, normal costs then 2x; cointegration's +1.55% becomes -14%. 5) If there's time, the Pair lab with the default EEM / FXI 2022: a trade where the gap closed still lost money, because with a beta of 0.37 equal-dollar legs leave market exposure. If the app hasn't loaded in 30 seconds, switch to the backup video tab and keep talking. Full script: docs/PRESENTER_SCRIPT.md." });
r.s.addText("pairstradingproject-nus-ml.streamlit.app", { x: M, y: 1.5, w: W - 2 * M, h: 0.6, fontSize: 26, bold: true, color: HEX.accent, isTextBox: true, margin: 0, objectName: "app link" });
table(r.s, [["Page", "What it shows"],
  ["Overview", "Headline results and how the system works"],
  ["ETF universe map", "PCA fingerprints and OPTICS clusters for any window"],
  ["Pair explorer", "Any selected pair: prices, z-score, entry, exit and stop lines, real trades"],
  ["Backtest vs baselines", "Every strategy at 1x, 2x and 4x costs"],
  ["Final test and model", "Random-filter test, ROC and SHAP"],
  ["Pair lab", "Pick any two ETFs and a year: our screen, z-score chart and backtest"]],
  { x: M, y: 2.4, w: W - 2 * M, colW: [3.0, W - 2 * M - 3.0], size: 16, rowH: 0.55, align: L(2), name: "demo table" });
r.s.addText("Results pages read frozen files only, so every number matches this deck.", { x: M, y: 6.4, w: W - 2 * M, h: 0.4, fontSize: 13, color: HEX.muted, isTextBox: true, margin: 0 });

// ================================================================== 11. learnings and next steps
pres.addSection({ title: "11. Learnings and next steps" });
r = step(11, "What we learned", { who: "Lincoln",
  notes: "LINCOLN (0:30). Our main learning points. Costs decide everything when the edge is a few dollars a trade. Validation can fool you: a four-trade winner and an AUC that fell from 0.88 to 0.51. The fair test of a filter is a random filter with the same trade count. And two things surprised us: clustering didn't raise the pass rate, and the textbook hedging upgrades made results worse." });
table(r.s, [["Learning point", "What showed it"],
  ["Costs decide the sign when the edge is small", "$2-5 gross a trade against about $2.50 of costs"],
  ["Validation results can be luck", "The best validation model made 4 trades; AUC fell from 0.88 to 0.51"],
  ["Compare a filter with a random filter, not with no filter", "Random filters with the same trade count beat the model 72% of the time"],
  ["Fix the rules before seeing results", "The 20-trade minimum and a single final run kept the test honest"],
  ["Surprise: clustering doesn't make pairs pass more often", "9.4% pass inside clusters vs 8.2% overall; its value is fewer nonsense pairs"],
  ["Surprise: textbook upgrades made it worse", "Beta-weighted legs -2.1% and Kalman hedging -8.5% on validation"]],
  { x: M, y: 1.55, w: W - 2 * M, colW: [5.2, W - 2 * M - 5.2], size: 15, rowH: 0.72, align: L(2), name: "learnings table" });

r = step(11, "Obstacles we hit", { who: "Lincoln",
  notes: "LINCOLN (0:20). The obstacles, and what we did about each. The biggest ones were pairs that weren't really hedges, a baseline that traded on noise, three people working asynchronously with different AI tools, and keeping the final test untouched once we'd seen validation." });
table(r.s, [["Obstacle", "How we handled it"],
  ["'Pairs' that moved in opposite directions", "Added a rule rejecting beta at or below 0"],
  ["Distance baseline picked near-twins (SPY vs IVV)", "Kept it textbook as a fair yardstick and disclosed it"],
  ["Three people, different AI tools, working asynchronously", "One frozen dataset, one config file, phase checkpoints and hand-off notes"],
  ["Temptation to retune after seeing results", "Rules set first, model hashed, one final run, research labelled post-hoc"],
  ["Heavy cloud build and slow cold starts for the app", "App reads saved files only; wake it early; backup video for the demo"]],
  { x: M, y: 1.55, w: W - 2 * M, colW: [5.2, W - 2 * M - 5.2], size: 15, rowH: 0.8, align: L(2), name: "obstacles table" });

r = step(11, "Limitations", { who: "Lincoln",
  notes: "LINCOLN (0:20). The limits we want you to know about. None of them would turn the result positive, and most would make it worse. The last one is a gap against the brief: the app is deployed, but we have no separate API or monitoring layer." });
table(r.s, [["Limitation", "Effect on the result"],
  ["Closed ETFs are missing (survivorship bias)", "Flatters every strategy"],
  ["Equal-dollar legs, not beta-weighted", "Leaves some market exposure; beta-weighting tested worse"],
  ["Validation chose both model and threshold", "Validation numbers are optimistic"],
  ["31 test trades; only 2-3 of 10 slots in use", "Wide uncertainty around every number"],
  ["Simple cost model (no bid-ask spread or hard-to-borrow fees)", "Real costs are higher"],
  ["Streamlit app only: no separate API, monitoring or alerting", "Not yet production-grade"]],
  { x: M, y: 1.55, w: W - 2 * M, colW: [6.0, W - 2 * M - 6.0], size: 15, rowH: 0.72, align: L(2), name: "limitations table" });

r = step(11, "Business use and next steps", { who: "Lincoln",
  notes: "LINCOLN (0:30). Where this could go. The value today is the research tool, not the alpha: an honest pair screener and backtester with leakage checks built in, for student funds, research teams or teaching. For the strategy, the next step is cost-aware entry with an ML target of 'profitable after costs', tested on data we haven't seen, 2027 onward or paper trading. That target already ranked validation trades better, AUC 0.63 against 0.52." });
{
  const [a, b] = split(r.box, 0.5, 0.5);
  table(r.s, [["Business use", ""],
    ["Who", "Student funds, quant research teams, finance courses"],
    ["Product", "Pair screener and honest backtester (the Pair lab), leakage checks built in"],
    ["Model", "Free screener; paid tier for more universes, live data and alerts"],
    ["Needs first", "Live data feed, API, monitoring, a paper-trading record"]],
    { x: a.x, y: a.y, w: a.w, colW: [1.6, a.w - 1.6], size: 14, rowH: 0.85, align: L(2), name: "business table" });
  table(r.s, [["#", "Next step for the strategy"],
    ["1", "Cost-aware entry + 'profitable after costs' target (validation AUC 0.63 vs 0.52), tested on 2027+ data"],
    ["2", "A larger, less similar universe, to fill more than 2-3 of the 10 slots"],
    ["3", "Cheaper execution: trade at the close, net opposite trades"],
    ["4", "Add an API and monitoring layer for production use"]],
    { x: b.x, y: b.y, w: b.w, colW: [0.5, b.w - 0.5], size: 14, rowH: 0.85, hl: [1], align: L(2), name: "next steps table" });
}

s = pres.addSlide({ masterName: "COVER", sectionTitle: "11. Learnings and next steps" });
SLIDE_NO++;
s.addText("We built it carefully, tested it once, and can explain why it doesn't beat cash", { placeholder: "title" });
s.addText([
  { text: "Live app: pairstradingproject-nus-ml.streamlit.app", options: { breakLine: true } },
  { text: "Repo: github.com/ETF-Pair-Arbitrage-ML/PairsTradingProj", options: { breakLine: true } },
  { text: "Every chart rebuilds with python -m scripts.presentation_figures", options: { breakLine: true, color: HEX.muted } },
  { text: " ", options: { breakLine: true } },
  { text: "Thank you. Questions?", options: { bold: true, color: HEX.accent } },
], { placeholder: "body" });
s.addNotes("LINCOLN (0:15). To sum up: we built it carefully, tested it once, and we can explain exactly why it doesn't beat cash and what might. Everything is in the repo, with setup instructions, and every chart rebuilds from saved files. Thank you. We're happy to take questions. (Q&A answers: docs/LEARNING_GUIDE.md, 'Likely judge questions'.)");

pres.writeFile({ fileName: OUT }).then(async () => {
  const theme = process.env.APPLY_THEME_JS;
  if (theme) {
    const { applyTheme } = require(theme);
    await applyTheme(OUT, THEME);
  }
  console.log(`Wrote ${OUT} (${SLIDE_NO} slides)`);
});
