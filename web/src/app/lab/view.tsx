"use client";
import { useCallback, useEffect, useState } from "react";
import clsx from "clsx";
import PairChart, { REASON } from "@/components/PairChart";
import { Badge, Callout, Card, Label, PageHeader, Segmented, Select, Skeleton, Stat } from "@/components/ui";
import { api, EngineBadge, useEngine } from "@/lib/api";
import { num, pct, tone, usd } from "@/lib/format";
import meta from "../../../public/data/meta.json";

interface LabResult {
  etf1: string; etf2: string;
  periods: { formation_start: string; formation_end: string; trading_start: string; trading_end: string };
  screen: { passes: boolean; checks: { rule: string; passed: boolean }[]; coint_pvalue: number; beta: number; half_life: number; n_crossings: number; n_days: number };
  series: { dates: string[]; price1: number[]; price2: number[]; z: (number | null)[] };
  trades: { entry_date: string; exit_date: string; signal_date: string; exit_signal_date: string; direction: number; exit_reason: string; holding_days: number; net_pnl: number; costs: number }[];
  metrics: { total_return: number; n_trades: number };
}
interface SearchResult { group: string; formation_start: string; formation_end: string; n_etfs: number; n_tested: number; n_passed: number; expected_by_luck: number; pairs: { etf1: string; etf2: string; coint_pvalue: number; half_life: number; n_crossings: number; beta: number; passes: boolean }[] }

const tickers = [...meta.universe].sort((a, b) => a.ticker.localeCompare(b.ticker));
const groups = ["sector", "country", "broad", "bond", "commodity"];
const sig = meta.config.signals;
const DateInput = ({ value, set, max }: { value: string; set: (v: string) => void; max: string }) => (
  <input type="date" value={value} min="2012-01-31" max={max} onChange={(e) => e.target.value && set(e.target.value)}
    className="w-full rounded-xl border border-line bg-panel-2 px-3.5 py-2.5 text-sm text-fg outline-none [color-scheme:dark] focus:border-accent/60" />
);

export default function Lab() {
  const engine = useEngine();
  const [tab, setTab] = useState<"test" | "find">("test");
  const [a, setA] = useState("EEM");
  const [b, setB] = useState("FXI");
  const [fEnd, setFEnd] = useState("2021-12-31");
  const [months, setMonths] = useState<3 | 6 | 9 | 12>(6);
  const [cost, setCost] = useState(1);
  const [res, setRes] = useState<LabResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const [group, setGroup] = useState("sector");
  const [sEnd, setSEnd] = useState("2021-12-31");
  const [found, setFound] = useState<SearchResult | null>(null);
  const [searching, setSearching] = useState(false);

  const run = useCallback(async (x = a, y = b, fe = fEnd) => {
    if (x === y) { setErr("Pick two different ETFs."); return; }
    setBusy(true); setErr(null);
    try { setRes(await api<LabResult>("/lab/pair", { etf1: x, etf2: y, formation_end: fe, trade_months: months, cost_mult: cost })); }
    catch (e) { setErr((e as Error).message); }
    setBusy(false);
  }, [a, b, fEnd, months, cost]);

  // Run the default pair once the engine answers, so the page opens with a result.
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (engine === "online" && !res && !busy) run();
  }, [engine]); // eslint-disable-line react-hooks/exhaustive-deps

  const search = async () => {
    setSearching(true); setErr(null);
    try { setFound(await api<SearchResult>("/lab/search", { group, formation_end: sEnd })); }
    catch (e) { setErr((e as Error).message); }
    setSearching(false);
  };

  const tryPair = (x: string, y: string) => { setA(x); setB(y); setFEnd(sEnd); setTab("test"); setTimeout(() => run(x, y, sEnd), 0); window.scrollTo({ top: 300, behavior: "smooth" }); };
  const opts = tickers.map((t) => ({ value: t.ticker, label: `${t.ticker} · ${t.group}` }));
  const net = res ? res.trades.reduce((s, t) => s + t.net_pnl, 0) : 0;

  return (
    <>
      <PageHeader eyebrow="Tools · Pair lab" title="Test your own pair with our exact rules."
        intro="Pick two of our 100 ETFs and a 12-month learning period. Our real Python engine runs the same four-rule screen the method uses, draws the gap's z-score, then trades the next months with the frozen rules and costs.">
        <div className="mt-6 flex flex-wrap items-center gap-3"><EngineBadge state={engine} /><span className="text-xs text-faint">A learning tool. Results are not part of the tested strategy, are not saved, and are not advice.</span></div>
      </PageHeader>

      <div className="mx-auto max-w-7xl px-6 py-10">
        <Segmented value={tab} onChange={setTab} options={[{ value: "test", label: "Test a pair" }, { value: "find", label: "Find pairs in a group" }]} />
        {err && <Card className="mt-4 border-neg/40 text-sm text-neg">{err}</Card>}
        {engine === "offline" && <div className="mt-4"><Callout tone="warn" title="The live engine is unreachable">The Pair lab needs the Python engine. Every other page uses saved results and still works. Try again in a minute.</Callout></div>}

        {tab === "test" && (
          <>
            <Card className="mt-6">
              <div className="grid gap-4 md:grid-cols-[1fr_1fr_1fr_auto_auto] md:items-end">
                <div><Label>First ETF</Label><Select value={a} onChange={setA} options={opts} /></div>
                <div><Label>Second ETF</Label><Select value={b} onChange={setB} options={opts} /></div>
                <div><Label>Learning period ends</Label><DateInput value={fEnd} set={setFEnd} max="2026-11-04" /></div>
                <div><Label>Then trade for</Label><Segmented value={months} onChange={setMonths} options={[3, 6, 9, 12].map((m) => ({ value: m as 3 | 6 | 9 | 12, label: `${m}m` }))} /></div>
                <div><Label>Costs</Label><Segmented value={cost} onChange={setCost} options={[{ value: 0, label: "0" }, { value: 1, label: "1x" }, { value: 2, label: "2x" }, { value: 4, label: "4x" }]} /></div>
              </div>
              <div className="mt-5 flex items-center gap-4">
                <button onClick={() => run()} disabled={busy || engine !== "online"} className="rounded-xl bg-white px-6 py-2.5 text-sm font-medium text-black transition hover:bg-white/90 disabled:opacity-40">
                  {busy ? "Running…" : "Run the lab"}
                </button>
                {res && <span className="text-xs text-faint">Learning {res.periods.formation_start} → {res.periods.formation_end} · Trading {res.periods.trading_start} → {res.periods.trading_end}</span>}
              </div>
            </Card>

            {busy && !res && <Skeleton h={500} className="mt-6" />}
            {res && (
              <div className={clsx("mt-6 space-y-6 transition-opacity", busy && "opacity-50")}>
                <div className="grid gap-4 lg:grid-cols-[1fr_1.3fr]">
                  <Card>
                    <div className="flex items-center justify-between">
                      <div className="text-lg font-semibold">{res.etf1} / {res.etf2}</div>
                      {res.screen.passes ? <Badge tone="pos">Passes all 4 rules</Badge> : <Badge tone="neg">Fails the screen</Badge>}
                    </div>
                    <ul className="mt-5 space-y-3">
                      {res.screen.checks.map((c) => (
                        <li key={c.rule} className="flex items-start gap-3 text-sm">
                          <span className={clsx("mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-bold", c.passed ? "bg-pos/15 text-pos" : "bg-neg/15 text-neg")}>{c.passed ? "✓" : "✕"}</span>
                          <span className={c.passed ? "text-fg" : "text-muted"}>{c.rule}</span>
                        </li>
                      ))}
                    </ul>
                    <p className="mt-5 text-xs leading-relaxed text-faint">
                      {res.screen.passes ? "Our method would consider trading it, if clustering also grouped the two together." : "Our method would not trade it. You can still see below what would have happened."}
                    </p>
                  </Card>
                  <div className="grid grid-cols-2 gap-3">
                    <Stat label="Cointegration p-value" value={num(res.screen.coint_pvalue, 4)} sub="chance a gap this tidy is luck" />
                    <Stat label="Hedge ratio (beta)" value={num(res.screen.beta, 3)} sub={`${res.etf2} +1% → ${res.etf1} ${res.screen.beta >= 0 ? "+" : ""}${num(res.screen.beta)}%`} />
                    <Stat label="Half-life" value={`${num(res.screen.half_life, 1)}d`} sub="days for half the gap to close" />
                    <Stat label="Mean crossings" value={res.screen.n_crossings} sub="in the learning year" />
                  </div>
                </div>

                <Card pad={false}>
                  <div className="border-b border-line px-5 py-3 text-sm font-medium">The gap over time</div>
                  <div className="p-2">
                    <PairChart dates={res.series.dates} p1={res.series.price1} p2={res.series.price2} z={res.series.z} etf1={res.etf1} etf2={res.etf2}
                      formationEnd={res.series.dates.filter((d) => d <= res.periods.formation_end).slice(-1)[0]}
                      trades={res.trades} bands={{ entry: sig.entry_z, exit: sig.exit_z, stop: sig.stop_z }} />
                  </div>
                </Card>

                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  <Stat label="Net profit" value={usd(net)} valueClass={tone(net)} />
                  <Stat label="Return on $10,000" value={pct(res.metrics.total_return)} valueClass={tone(res.metrics.total_return)} />
                  <Stat label="Trades" value={res.trades.length} />
                  <Stat label="Won after costs" value={`${res.trades.filter((t) => t.net_pnl > 0).length} / ${res.trades.length}`} />
                </div>
                {res.trades.length === 0 ? (
                  <Callout>No trades: the gap never stretched past ±{sig.entry_z} in the trading period.</Callout>
                ) : (
                  <Card pad={false} className="overflow-x-auto">
                    <table className="tbl">
                      <thead><tr><th>Entry</th><th>Exit</th><th>Position</th><th>Closed by</th><th className="r">Days</th><th className="r">Costs</th><th className="r">Net P&amp;L</th></tr></thead>
                      <tbody>{res.trades.map((t, i) => (
                        <tr key={i}>
                          <td className="num">{t.entry_date}</td><td className="num">{t.exit_date}</td>
                          <td>{t.direction > 0 ? `Long ${res.etf1} / short ${res.etf2}` : `Short ${res.etf1} / long ${res.etf2}`}</td>
                          <td><Badge tone={t.exit_reason === "converge" ? "pos" : t.exit_reason === "stop" ? "neg" : "neutral"}>{REASON[t.exit_reason] ?? t.exit_reason}</Badge></td>
                          <td className="r num">{t.holding_days}</td><td className="r num text-muted">{usd(t.costs, 2, false)}</td>
                          <td className={clsx("r num", tone(t.net_pnl))}>{usd(t.net_pnl)}</td>
                        </tr>
                      ))}</tbody>
                    </table>
                  </Card>
                )}
                <p className="text-xs leading-relaxed text-faint">
                  Each trade is $1,000 long and $1,000 short, signal at the close, filled at the next open. Why can &quot;gap closed&quot; lose and a stop-loss win?
                  Both legs are the same dollar size but the hedge ratio here is {num(res.screen.beta)}, not 1, so profit also depends on how the two ETFs moved
                  overall. That imperfect hedge is a known limitation of equal-dollar sizing.
                </p>
              </div>
            )}
          </>
        )}

        {tab === "find" && (
          <>
            <Card className="mt-6">
              <div className="grid gap-4 md:grid-cols-[1fr_1fr_auto] md:items-end">
                <div><Label>ETF group</Label><Segmented value={group} onChange={setGroup} options={groups.map((g) => ({ value: g, label: g[0].toUpperCase() + g.slice(1) }))} /></div>
                <div><Label>Learning period ends</Label><DateInput value={sEnd} set={setSEnd} max="2026-12-04" /></div>
                <button onClick={search} disabled={searching || engine !== "online"} className="rounded-xl bg-white px-6 py-2.5 text-sm font-medium text-black transition hover:bg-white/90 disabled:opacity-40">
                  {searching ? "Testing every pair…" : "Search the group"}
                </button>
              </div>
              <p className="mt-4 text-xs text-faint">The lab tests every pair in the group with our four rules, the same way the method screens each cluster.</p>
            </Card>
            {found && (
              <div className="mt-6 space-y-4">
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  <Stat label="ETFs in the group" value={found.n_etfs} />
                  <Stat label="Pairs tested" value={found.n_tested} />
                  <Stat label="Passed all 4 rules" value={found.n_passed} valueClass="text-accent" />
                  <Stat label="Expected by luck at 5%" value={`≈ ${Math.round(found.expected_by_luck)}`} valueClass="text-warn" />
                </div>
                <Callout tone="warn">At a 5% bar, about {Math.round(found.expected_by_luck)} of {found.n_tested} pairs would pass the cointegration test by luck alone. That multiple-testing problem is what the clustering step is there to shrink.</Callout>
                <Card pad={false} className="overflow-x-auto">
                  <table className="tbl">
                    <thead><tr><th>Pair</th><th className="r">Coint. p-value</th><th className="r">Half-life</th><th className="r">Crossings</th><th className="r">Beta</th><th></th></tr></thead>
                    <tbody>{found.pairs.filter((p) => p.passes).map((p) => (
                      <tr key={p.etf1 + p.etf2}>
                        <td className="font-medium">{p.etf1} <span className="text-faint">/</span> {p.etf2}</td>
                        <td className="r num">{num(p.coint_pvalue, 4)}</td><td className="r num">{num(p.half_life, 1)}d</td>
                        <td className="r num">{p.n_crossings}</td><td className="r num">{num(p.beta)}</td>
                        <td className="r"><button onClick={() => tryPair(p.etf1, p.etf2)} className="text-xs font-medium text-accent hover:underline">Test this pair →</button></td>
                      </tr>
                    ))}</tbody>
                  </table>
                </Card>
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
}
