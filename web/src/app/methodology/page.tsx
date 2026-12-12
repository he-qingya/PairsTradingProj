import type { Metadata } from "next";
import Link from "next/link";
import { Callout, Card, PageHeader, Reveal } from "@/components/ui";
import meta from "../../../public/data/meta.json";

export const metadata: Metadata = { title: "Methodology" };

const c = meta.config;
const STEPS = [
  {
    id: "data", n: "01", t: "Freeze the data",
    what: `${meta.n_etfs} US ETFs across five groups (sector, country, broad market, bonds, commodities) plus VIX: adjusted daily open and close from 3 Jan 2011 to 4 Dec 2026, ${meta.n_days.toLocaleString()} trading days.`,
    why: "Downloaded once and hashed. Every later step reads the same frozen files, so anyone can reproduce every number.",
    link: ["/universe", "See the universe"],
  },
  {
    id: "windows", n: "02", t: "Roll the windows",
    what: `Learn on ${12} months, trade the next ${6}, then slide forward 6 months: 30 windows. Train 2012–2020 (18), validation 2021–2023 (6), final test 2024–2026 (6).`,
    why: "Relationships between ETFs drift. Refitting every six months uses only what was known at the time and tests the method across very different markets.",
    link: ["/pairs", "Browse the windows"],
  },
  {
    id: "clustering", n: "03", t: "Find look-alikes with PCA and OPTICS",
    what: "PCA turns each ETF's year of daily returns into a 5-number fingerprint of how it follows hidden market themes. OPTICS groups tightly packed fingerprints without being told how many groups to find; outliers stay ungrouped.",
    why: "Testing all ~4,800 pairs would produce ~240 lucky passes at a 5% bar. Searching only inside groups cuts that to ~160 tests and ~8 lucky passes. DBSCAN and k-means were compared and kept as alternatives.",
    link: ["/universe", "Explore the clusters"],
  },
  {
    id: "screening", n: "04", t: "Screen every candidate pair",
    what: `Fit ln(P₁) = α + β·ln(P₂) on the learning year only. Keep a pair if Engle-Granger p < ${c.pair_screening.coint_pvalue_max}, half-life ${c.pair_screening.half_life_min_days}–${c.pair_screening.half_life_max_days} days, at least ${c.pair_screening.min_mean_crossings} mean crossings, and β > 0.`,
    why: "Cointegration means the gap keeps coming back, not just that prices move together. The half-life and crossing rules make sure it comes back often enough to trade in six months. β > 0 rules out opposite-moving pairs, which are a doubled market bet rather than a hedge.",
    link: ["/lab", "Screen your own pair"],
  },
  {
    id: "trading", n: "05", t: "Trade the gap",
    what: `z = (spread − mean) / std with the learning-year mean and std held fixed. Enter when |z| > ${c.signals.entry_z}, take profit at |z| ≤ ${c.signals.exit_z}, stop at |z| ≥ ${c.signals.stop_z}, or give up after ${c.signals.max_hold_days} trading days. Signal at the close, fill at the next open.`,
    why: `A $${c.sizing.starting_capital.toLocaleString()} account with ${c.sizing.n_slots} slots of $${c.sizing.leg_notional.toLocaleString()} a side (equal dollars), ${(c.costs.transaction_cost_rate * 100).toFixed(2)}% per leg per trade and ${(c.costs.borrow_fee_annual * 100).toFixed(0)}% a year to borrow the short. Baselines go through the identical engine.`,
    link: ["/backtest", "Compare the strategies"],
  },
  {
    id: "filter", n: "06", t: "Filter signals with machine learning",
    what: "Label each signal 1 if the gap converges before a stop or timeout. Ten point-in-time features: z, its 5-day change, half-life, spread width, 60-day correlation and its stability, VIX, the S&P 500's 20-day return, same-group flag and days into the window.",
    why: "Logistic regression and XGBoost were trained on 2012–2020 and chosen on 2021–2023 by Sharpe after costs, not accuracy. XGBoost depth 3 with a 0.30 threshold won. Then config, model and threshold were frozen, and a test fails if any of them changes.",
    link: ["/model", "See the model"],
  },
  {
    id: "test", n: "07", t: "Test it once",
    what: "One run on 2 Jan 2024 to 4 Dec 2026 at normal, double and quadruple costs, against four baselines (no filter, cointegration only, distance, cash), 200 random filters, Newey-West t-statistics and SHAP.",
    why: "A validation win can be luck from choosing among many options. Only an untouched period tells you whether an edge is real. Ours wasn't, and we say so.",
    link: ["/model", "Read the final test"],
  },
];

const SAFEGUARDS = [
  ["Look-ahead bias", "Pair fits, z-score mean and std, PCA and clustering all use the learning year only. Refitting 120 random saved pairs matched to 8 decimal places."],
  ["Next-day execution", "All 5,244 saved trades enter at the open after the signal day. Features that use the same day's close are therefore safe."],
  ["Feature leakage", "Scramble test: shuffling every price after a cut-off left all 10 features before it unchanged."],
  ["Label leakage", "Training examples whose outcome ends after 31 Dec 2020 are purged; windows force-close every trade at their end."],
  ["Test-set snooping", "The test years were never touched while choosing the model. The model file's hash is recorded and the test ran once."],
  ["Survivorship bias", "Not fixable with free data: the 100 ETFs still exist today. Stated as a limitation; it flatters every strategy, baselines included."],
];

const TEAM = [
  ["Lincoln You", "Tech Lead", "Data, rolling windows, backtester, baselines, final test integration, web app and presentation."],
  ["Muhammad Syahid", "Analyst 1 · Pair selection", "PCA fingerprints, OPTICS clustering, cointegration screening, universe map and pair explorer."],
  ["He Qingya", "Analyst 2 · ML filter", "Opportunity dataset, features and labels, model selection, threshold sweep, random-filter check and SHAP."],
];

export default function Methodology() {
  return (
    <>
      <PageHeader eyebrow="Methodology" title="How the system works, step by step."
        intro="Seven steps from raw prices to one honest result. Every number below lives in one frozen config file, and every step has automated tests (over 150 in total) that rerun on each change." />

      <div className="mx-auto grid max-w-7xl gap-12 px-6 py-14 lg:grid-cols-[220px_1fr]">
        <nav className="sticky top-24 hidden h-fit space-y-1 lg:block">
          {STEPS.map((s) => (
            <a key={s.id} href={`#${s.id}`} className="flex gap-3 rounded-lg px-3 py-2 text-sm text-muted transition hover:bg-white/[0.04] hover:text-fg">
              <span className="num text-faint">{s.n}</span>{s.t.split(" with")[0]}
            </a>
          ))}
          <a href="#safeguards" className="flex gap-3 rounded-lg px-3 py-2 text-sm text-muted hover:bg-white/[0.04] hover:text-fg"><span className="num text-faint">✓</span>Safeguards</a>
          <a href="#team" className="flex gap-3 rounded-lg px-3 py-2 text-sm text-muted hover:bg-white/[0.04] hover:text-fg"><span className="num text-faint">→</span>Team</a>
        </nav>

        <div className="space-y-6">
          {STEPS.map((s) => (
            <Reveal key={s.id}>
              <section id={s.id} className="card scroll-mt-24 p-7 md:p-9">
                <div className="flex items-center gap-4">
                  <span className="num flex h-11 w-11 items-center justify-center rounded-xl border border-line-strong text-sm font-semibold text-accent">{s.n}</span>
                  <h2 className="text-xl font-semibold tracking-tight md:text-2xl">{s.t}</h2>
                </div>
                <div className="mt-6 grid gap-6 md:grid-cols-2">
                  <div><div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-faint">What we did</div><p className="mt-2 text-[15px] leading-relaxed text-[#c9cdd6]">{s.what}</p></div>
                  <div><div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-faint">Why</div><p className="mt-2 text-[15px] leading-relaxed text-muted">{s.why}</p></div>
                </div>
                <Link href={s.link[0]} className="mt-6 inline-block text-sm text-accent hover:underline">{s.link[1]} →</Link>
              </section>
            </Reveal>
          ))}

          <section id="safeguards" className="scroll-mt-24 pt-10">
            <h2 className="text-2xl font-semibold tracking-tight">Data safeguards</h2>
            <p className="mt-2 text-[15px] text-muted">Each check is an automated test in the repository, so it reruns on every change.</p>
            <div className="mt-6 grid gap-3 md:grid-cols-2">
              {SAFEGUARDS.map(([t, d]) => (
                <Card key={t}><div className="flex items-center gap-2 font-medium"><span className="flex h-5 w-5 items-center justify-center rounded-full bg-pos/15 text-[11px] text-pos">✓</span>{t}</div><p className="mt-2 text-sm leading-relaxed text-muted">{d}</p></Card>
              ))}
            </div>
          </section>

          <section className="pt-10">
            <h2 className="text-2xl font-semibold tracking-tight">Architecture</h2>
            <div className="mt-6 grid gap-3 md:grid-cols-3">
              {[
                ["Research code", "Python: pandas, statsmodels, scikit-learn, XGBoost, SHAP. One shared backtester and one frozen config for every strategy."],
                ["Live engine", "FastAPI service that runs the same Python code for the Pair lab and what-if tools, with health monitoring, rate limits and interactive API docs."],
                ["This website", "Next.js on Vercel. Frozen results are exported to static JSON, so every results page loads instantly even when the engine sleeps."],
              ].map(([t, d]) => <Card key={t}><div className="font-medium">{t}</div><p className="mt-2 text-sm leading-relaxed text-muted">{d}</p></Card>)}
            </div>
            <div className="mt-5"><Callout>Reproduce everything: clone the repository, install the pinned requirements and run <span className="num text-fg">python -m pytest</span>. The README lists every command.</Callout></div>
          </section>

          <section id="team" className="scroll-mt-24 pt-10">
            <h2 className="text-2xl font-semibold tracking-tight">The team</h2>
            <div className="mt-6 grid gap-3 md:grid-cols-3">
              {TEAM.map(([n, r, d]) => (
                <Card key={n}>
                  <div className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-accent/40 to-accent-2/40 text-sm font-semibold">{n.split(" ").map((x) => x[0]).slice(0, 2).join("")}</div>
                  <div className="mt-4 font-semibold">{n}</div>
                  <div className="text-xs text-accent">{r}</div>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{d}</p>
                </Card>
              ))}
            </div>
            <p className="mt-4 text-sm text-faint">NUS Fintech Society, ML/AI capstone 2026.</p>
          </section>
        </div>
      </div>
    </>
  );
}
