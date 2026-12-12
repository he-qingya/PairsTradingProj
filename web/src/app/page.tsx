import Link from "next/link";
import HeroChart from "@/components/HeroChart";
import Sparkline from "@/components/Sparkline";
import { CountUp, Eyebrow, Reveal } from "@/components/ui";
import { STRATEGY_COLORS, STRATEGY_NAMES, STRATEGY_ORDER, type ScoreRow } from "@/lib/constants";
import { num, pct, tone } from "@/lib/format";
import scoreboard from "../../public/data/scoreboard.json";
import final from "../../public/data/final.json";
import meta from "../../public/data/meta.json";

const board = scoreboard as ScoreRow[];
const test1x = Object.fromEntries(board.filter((r) => r.split === "test" && r.cost_mult === 1).map((r) => [r.strategy, r]));
const val1x = board.find((r) => r.split === "val" && r.cost_mult === 1 && r.strategy === "ml_filtered")!;
const coint2x = board.find((r) => r.split === "test" && r.cost_mult === 2 && r.strategy === "coint")!;
const nPairs = meta.tests_summary.filter((t) => t.method === "coint").reduce((a, t) => a + t.n_candidates, 0);

const STEPS = [
  { n: "01", t: "Freeze the data", d: "100 US ETFs and VIX, adjusted daily prices from Jan 2011 to 4 Dec 2026. Downloaded once.", href: "/methodology#data" },
  { n: "02", t: "Roll the windows", d: "Learn on 12 months, trade the next 6, slide forward 6. Thirty windows, three eras.", href: "/methodology#windows" },
  { n: "03", t: "Find look-alikes", d: "PCA compresses each ETF's returns into a 5-factor fingerprint. OPTICS groups similar ones.", href: "/universe" },
  { n: "04", t: "Screen the pairs", d: "Engle-Granger p < 0.05, half-life 1–60 days, 12+ mean crossings, positive beta.", href: "/pairs" },
  { n: "05", t: "Trade the gap", d: "Enter at |z| > 2, exit at 0.5, stop at 3.5 or after 20 days. Next-open fills, real costs.", href: "/backtest" },
  { n: "06", t: "Filter with ML", d: "XGBoost scores each signal's odds of converging. Trade only if the score clears 0.30.", href: "/model" },
  { n: "07", t: "Test it once", d: "Tune on 2021–23, freeze, then one run on 2024–26 against four baselines and 200 random filters.", href: "/model" },
];

const FINDINGS = [
  { k: `${val1x ? pct(val1x.total_return) : ""} → ${pct(test1x.ml_filtered.total_return)}`, t: "Validation is not proof", d: "The filter looked good on 2021–23, but random filters matched it. On the untouched test years it lost." },
  { k: num(final.classification.roc_auc, 2), t: "The filter had no real skill", d: `Test ROC-AUC of 0.51, where 0.5 is a coin flip. ${pct(final.random_test.share_beating_model_return, 1, false)} of random filters beat it.` },
  { k: `${pct(test1x.coint.total_return)} → ${pct(coint2x.total_return, 1)}`, t: "Costs decide everything", d: "Cointegration-only's small test gain flips to a 14% loss once trading costs double." },
  { k: "~4,800 → ~160", t: "Clustering cuts false positives", d: "Testing only inside OPTICS groups means far fewer cointegration tests, so far fewer pairs pass by luck." },
];

export default function Home() {
  return (
    <>
      {/* ---------------- Hero ---------------- */}
      <section className="relative overflow-hidden">
        <div className="pointer-events-none absolute inset-0 glow-top" />
        <div className="pointer-events-none absolute inset-0 bg-grid" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-6 pb-20 pt-16 md:pt-24 lg:grid-cols-[1.05fr_1fr]">
          <Reveal>
            <Eyebrow><span className="h-1.5 w-1.5 rounded-full bg-accent" />NUS Fintech Society · ML/AI capstone 2026</Eyebrow>
            <h1 className="mt-6 text-[44px] font-semibold leading-[1.04] tracking-[-0.03em] text-gradient md:text-[64px]">
              Statistical arbitrage on US ETFs, <span className="text-accent-gradient">filtered by machine learning.</span>
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-muted">
              We find ETFs that move together, bet on their price gap closing when it stretches too wide, and test whether an
              ML trade filter can tell the good bets from the bad. One backtester, realistic costs, and a final test we ran exactly once.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/model" className="group inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-medium text-black transition hover:bg-white/90">
                See the honest result <span className="transition-transform group-hover:translate-x-0.5">→</span>
              </Link>
              <Link href="/lab" className="inline-flex items-center gap-2 rounded-xl border border-line-strong bg-white/[0.03] px-5 py-3 text-sm font-medium text-fg transition hover:bg-white/[0.06]">
                Test your own pair
              </Link>
            </div>
          </Reveal>
          <Reveal delay={0.15}><HeroChart /></Reveal>
        </div>

        {/* stats strip */}
        <div className="relative border-y border-line bg-white/[0.015]">
          <div className="mx-auto grid max-w-7xl grid-cols-2 divide-line px-6 md:grid-cols-5 md:divide-x">
            {[
              { v: meta.n_etfs, l: "US ETFs" },
              { v: 15.9, d: 1, l: "years of daily prices" },
              { v: 30, l: "rolling windows" },
              { v: nPairs, l: "candidate pairs screened" },
              { v: 1, l: "untouched final test" },
            ].map((s, i) => (
              <div key={i} className="px-2 py-7 md:px-6">
                <div className="num text-3xl font-semibold tracking-tight"><CountUp to={s.v} decimals={s.d ?? 0} /></div>
                <div className="mt-1 text-sm text-muted">{s.l}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------- Headline result ---------------- */}
      <section className="mx-auto max-w-7xl px-6 py-24">
        <Reveal>
          <div className="text-xs font-semibold uppercase tracking-[0.16em] text-faint">Final test · 2 Jan 2024 to 4 Dec 2026 · normal costs · $10,000 account</div>
          <h2 className="mt-3 max-w-3xl text-3xl font-semibold tracking-tight md:text-4xl">
            No strategy beat cash in a way we can tell apart from luck.
          </h2>
          <p className="mt-4 max-w-3xl text-[15px] leading-relaxed text-muted">
            Five strategies, one backtester, same rules and costs. Every positive t-statistic in every period is below 1. We froze
            the model, ran the test once and report the result as it came out.
          </p>
        </Reveal>
        <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          {STRATEGY_ORDER.map((k, i) => {
            const r = test1x[k];
            const ours = k === "ml_filtered";
            return (
              <Reveal key={k} delay={i * 0.06}>
                <div className={`card relative h-full overflow-hidden p-5 ${ours ? "ring-1 ring-accent/40" : ""}`}>
                  {ours && <div className="pointer-events-none absolute inset-x-0 top-0 h-24 bg-[radial-gradient(60%_100%_at_50%_0%,rgba(91,140,255,0.18),transparent)]" />}
                  <div className="relative flex items-center justify-between">
                    <div className="flex items-center gap-2 text-sm font-medium">
                      <span className="h-2 w-2 rounded-full" style={{ background: STRATEGY_COLORS[k] }} />
                      {STRATEGY_NAMES[k]}
                    </div>
                    {ours && <span className="rounded-md bg-accent/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-accent">Ours</span>}
                  </div>
                  <div className={`num relative mt-5 text-3xl font-semibold tracking-tight ${tone(r.total_return)}`}>{pct(r.total_return)}</div>
                  <div className="relative mt-3"><Sparkline file={`equity/${k}_test_1x.json`} color={STRATEGY_COLORS[k]} /></div>
                  <dl className="relative mt-4 grid grid-cols-3 gap-2 border-t border-line pt-4 text-xs">
                    <div><dt className="text-faint">Sharpe</dt><dd className="num mt-0.5 text-fg">{num(r.sharpe)}</dd></div>
                    <div><dt className="text-faint">Trades</dt><dd className="num mt-0.5 text-fg">{r.n_trades}</dd></div>
                    <div><dt className="text-faint">t-stat</dt><dd className="num mt-0.5 text-fg">{r.t_newey_west === null ? "n/a" : num(r.t_newey_west)}</dd></div>
                  </dl>
                </div>
              </Reveal>
            );
          })}
        </div>
        <Reveal delay={0.2}>
          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 text-sm text-muted">
            <span>t-statistics use Newey-West standard errors on daily returns. Above about 2 would be convincing.</span>
            <Link href="/backtest" className="text-accent hover:underline">Compare every period and cost level →</Link>
          </div>
        </Reveal>
      </section>

      {/* ---------------- Pipeline ---------------- */}
      <section className="relative border-y border-line bg-panel/60">
        <div className="mx-auto max-w-7xl px-6 py-24">
          <Reveal>
            <div className="text-xs font-semibold uppercase tracking-[0.16em] text-faint">The system</div>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">Seven steps, no peeking at the future.</h2>
            <p className="mt-4 max-w-2xl text-[15px] leading-relaxed text-muted">
              Every rule lives in one frozen config file. A test fails if any value changes after the final run.
            </p>
          </Reveal>
          <div className="relative mt-14">
            <div className="absolute left-0 right-0 top-[22px] hidden h-px bg-gradient-to-r from-transparent via-line-strong to-transparent lg:block" />
            <div className="grid gap-6 lg:grid-cols-7">
              {STEPS.map((s, i) => (
                <Reveal key={s.n} delay={i * 0.07}>
                  <Link href={s.href} className="group block">
                    <div className="relative z-10 flex h-11 w-11 items-center justify-center rounded-xl border border-line-strong bg-ink text-sm font-semibold text-accent transition group-hover:border-accent/60 group-hover:shadow-[0_0_24px_rgba(91,140,255,0.35)]">
                      <span className="num">{s.n}</span>
                    </div>
                    <div className="mt-5 text-[15px] font-semibold">{s.t}</div>
                    <p className="mt-2 text-sm leading-relaxed text-muted">{s.d}</p>
                  </Link>
                </Reveal>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ---------------- Findings ---------------- */}
      <section className="mx-auto max-w-7xl px-6 py-24">
        <Reveal>
          <div className="text-xs font-semibold uppercase tracking-[0.16em] text-faint">What we learned</div>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight md:text-4xl">Four findings worth more than a lucky backtest.</h2>
        </Reveal>
        <div className="mt-10 grid gap-4 md:grid-cols-2">
          {FINDINGS.map((f, i) => (
            <Reveal key={f.t} delay={i * 0.06}>
              <div className="card card-hover h-full p-7">
                <div className="num text-2xl font-semibold tracking-tight text-accent-gradient">{f.k}</div>
                <div className="mt-4 text-lg font-semibold">{f.t}</div>
                <p className="mt-2 text-[15px] leading-relaxed text-muted">{f.d}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ---------------- Explore ---------------- */}
      <section className="mx-auto max-w-7xl px-6 pb-8">
        <Reveal>
          <div className="relative overflow-hidden rounded-3xl border border-line bg-[radial-gradient(120%_120%_at_0%_0%,rgba(91,140,255,0.16),transparent_50%),radial-gradient(120%_120%_at_100%_100%,rgba(139,92,246,0.14),transparent_50%)] p-10 md:p-14">
            <div className="grid items-center gap-10 md:grid-cols-[1.2fr_1fr]">
              <div>
                <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">Try it on any two ETFs.</h2>
                <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-muted">
                  The Pair lab runs our real Python code: the same four-rule screen, the same spread fit and the same backtester
                  with costs. Pick a pair and a learning year, and see what our rules would have done.
                </p>
                <div className="mt-7 flex flex-wrap gap-3">
                  <Link href="/lab" className="rounded-xl bg-white px-5 py-3 text-sm font-medium text-black transition hover:bg-white/90">Open the Pair lab</Link>
                  <Link href="/pairs" className="rounded-xl border border-line-strong px-5 py-3 text-sm font-medium transition hover:bg-white/[0.05]">Browse the chosen pairs</Link>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-sm">
                {[["Universe map", "/universe", "PCA fingerprints and clusters"], ["Pair explorer", "/pairs", "Every chosen pair and trade"], ["Backtest", "/backtest", "Five strategies, three cost levels"], ["Final test", "/model", "Random filters and SHAP"]].map(([t, h, d]) => (
                  <Link key={h} href={h} className="card card-hover p-4">
                    <div className="font-medium">{t}</div>
                    <div className="mt-1 text-xs text-muted">{d}</div>
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </Reveal>
      </section>
    </>
  );
}
