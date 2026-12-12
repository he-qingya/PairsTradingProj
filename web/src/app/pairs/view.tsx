"use client";
import { useEffect, useState } from "react";
import clsx from "clsx";
import PairChart, { REASON } from "@/components/PairChart";
import { Badge, Card, Label, PageHeader, Segmented, Select, Skeleton, Stat } from "@/components/ui";
import { SPLIT_NAMES, useJson, type PairRow, type SplitKey, type Trade } from "@/lib/data";
import { fmtDate, num, usd } from "@/lib/format";
import { pairPrices, rebase, zscores } from "@/lib/prices";
import meta from "../../../public/data/meta.json";

type Method = "ml" | "coint" | "distance";
const METHODS: Record<Method, string> = { ml: "ML pairs (PCA + OPTICS + screen)", coint: "Cointegration only", distance: "Distance (top 20)" };
const RUNS: Record<Method, string[]> = { ml: ["ml_nofilter", "ml_filtered"], coint: ["coint"], distance: ["distance"] };
const RUN_LABEL: Record<string, string> = {
  ml_nofilter: "ML pairs, no filter", ml_filtered: "ML pairs + trade filter", coint: "Cointegration only", distance: "Distance",
};
const windows = meta.windows;
const sig = meta.config.signals;
const sizing = meta.config.sizing;

function useTrades(runs: string[], split: SplitKey) {
  const a = useJson<Trade[]>(runs[0] ? `trades/${runs[0]}_${split}.json` : null);
  const b = useJson<Trade[]>(runs[1] ? `trades/${runs[1]}_${split}.json` : null);
  return runs.map((r, i) => [r, i === 0 ? a : b] as const);
}

export default function PairExplorer() {
  const [split, setSplit] = useState<SplitKey>("val");
  const inSplit = windows.filter((w) => w.split === split);
  const [wid, setWid] = useState(inSplit[0].window_id);
  const [method, setMethod] = useState<Method>("ml");
  const [query, setQuery] = useState("");
  const [pick, setPick] = useState<string | null>(null);
  const [markerRun, setMarkerRun] = useState<string>("ml_nofilter");
  const w = windows.find((x) => x.window_id === wid) ?? inSplit[0];

  const pairsFile = useJson<PairRow[]>(`pairs/${w.window_id}.json`);
  const runs = useTrades(RUNS[method], split);

  const first = runs[0][1];
  const list = (() => {
    if (!pairsFile) return [];
    const count = (a: string, b: string) => (first ? first.filter((t) => t.window_id === w.window_id && t.etf1 === a && t.etf2 === b).length : 0);
    return pairsFile.filter((p) => p.method === method)
      .map((p) => ({ ...p, n: count(p.etf1, p.etf2) }))
      .sort((a, b) => b.n - a.n || a.coint_pvalue - b.coint_pvalue);
  })();
  const shown = list.filter((p) => !query || `${p.etf1} ${p.etf2}`.toLowerCase().includes(query.toLowerCase()));
  const pair = list.find((p) => `${p.etf1}/${p.etf2}` === pick) ?? list[0];

  const [series, setSeries] = useState<{ key: string; dates: string[]; p1: number[]; p2: number[]; z: number[] } | null>(null);
  const key = pair ? `${w.window_id}:${pair.etf1}/${pair.etf2}:${method}` : "";
  useEffect(() => {
    if (!pair) return;
    let live = true;
    pairPrices(pair.etf1, pair.etf2, w.formation_start, w.trading_end).then((s) => {
      if (live) setSeries({ key, dates: s.dates, p1: rebase(s.p1), p2: rebase(s.p2), z: zscores(s.p1, s.p2, pair) });
    });
    return () => { live = false; };
  }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  const pairTrades = (t: Trade[] | null | undefined) =>
    (t ?? []).filter((x) => pair && x.window_id === w.window_id && x.etf1 === pair.etf1 && x.etf2 === pair.etf2);
  const markerTrades = pairTrades(runs.find(([r]) => r === markerRun)?.[1] ?? runs[0][1]);

  const changeSplit = (s: SplitKey) => { setSplit(s); setWid(windows.find((x) => x.split === s)!.window_id); setPick(null); };
  const changeMethod = (m: Method) => { setMethod(m); setPick(null); setMarkerRun(RUNS[m][0]); };

  return (
    <>
      <PageHeader eyebrow="Research · Pair explorer" title="Every pair we chose, and every trade it made."
        intro="Pick a window and a pair-picking method. You'll see both prices, how unusual the gap between them was each day (the z-score), the pair's statistics, and every trade the backtester actually made on it." />

      <div className="mx-auto max-w-7xl px-6 py-10">
        <div className="grid gap-4 md:grid-cols-[auto_1fr_auto]">
          <div><Label>Period</Label><Segmented value={split} onChange={changeSplit} options={(["train", "val", "test"] as SplitKey[]).map((s) => ({ value: s, label: SPLIT_NAMES[s] }))} /></div>
          <div>
            <Label>Window</Label>
            <Select value={w.window_id} onChange={(v) => { setWid(v); setPick(null); }}
              options={inSplit.map((x) => ({ value: x.window_id, label: `${x.window_id} · trades ${fmtDate(x.trading_start, { month: "short", year: "numeric" })} to ${fmtDate(x.trading_end, { month: "short", year: "numeric" })}` }))} />
          </div>
          <div><Label>Method</Label><Segmented value={method} onChange={changeMethod} options={(Object.keys(METHODS) as Method[]).map((m) => ({ value: m, label: m === "ml" ? "ML pairs" : m === "coint" ? "Cointegration" : "Distance" }))} /></div>
        </div>

        {/* window timeline */}
        <div className="mt-6 flex gap-1 overflow-x-auto pb-1">
          {windows.map((x) => (
            <button key={x.window_id} onClick={() => { setSplit(x.split as SplitKey); setWid(x.window_id); setPick(null); }}
              title={`${x.window_id}: trades ${x.trading_start} to ${x.trading_end}`}
              className={clsx("h-8 min-w-[30px] flex-1 rounded-md text-[10px] font-medium transition num",
                x.window_id === w.window_id ? "bg-accent text-white shadow-[0_0_16px_rgba(91,140,255,0.5)]"
                  : x.split === "train" ? "bg-white/[0.04] text-faint hover:bg-white/[0.08]" : x.split === "val" ? "bg-accent-2/15 text-accent-2/80 hover:bg-accent-2/25" : "bg-accent-3/10 text-accent-3/80 hover:bg-accent-3/20")}>
              {x.window_id.slice(1)}
            </button>
          ))}
        </div>
        <div className="mt-2 flex gap-5 text-xs text-faint">
          <span>Learning {fmtDate(w.formation_start)} – {fmtDate(w.formation_end)}</span>
          <span>Trading {fmtDate(w.trading_start)} – {fmtDate(w.trading_end)}</span>
          <span className="ml-auto hidden gap-4 md:flex"><span>▪ train</span><span className="text-accent-2/80">▪ validation</span><span className="text-accent-3/80">▪ final test</span></span>
        </div>

        <div className="mt-8 grid gap-6 lg:grid-cols-[300px_1fr]">
          {/* pair list */}
          <Card pad={false} className="flex max-h-[860px] flex-col overflow-hidden">
            <div className="border-b border-line p-3">
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={`Search ${list.length} pairs…`}
                className="w-full rounded-lg border border-line bg-ink px-3 py-2 text-sm outline-none placeholder:text-faint focus:border-accent/60" />
            </div>
            <div className="flex-1 overflow-y-auto">
              {!pairsFile && <Skeleton h={300} className="m-3" />}
              {pairsFile && shown.length === 0 && <div className="p-5 text-sm text-muted">No pairs passed the screen for this window and method.</div>}
              {shown.slice(0, 400).map((p) => {
                const k = `${p.etf1}/${p.etf2}`;
                const active = pair && k === `${pair.etf1}/${pair.etf2}`;
                return (
                  <button key={k} onClick={() => setPick(k)}
                    className={clsx("flex w-full items-center justify-between border-b border-white/[0.04] px-4 py-2.5 text-left text-sm transition",
                      active ? "bg-accent/10 text-white" : "text-muted hover:bg-white/[0.03] hover:text-fg")}>
                    <span className="font-medium">{p.etf1} <span className="text-faint">/</span> {p.etf2}</span>
                    <span className="flex items-center gap-2 text-xs">
                      <span className="num text-faint">p {num(p.coint_pvalue, 3)}</span>
                      {p.n > 0 && <span className="num rounded bg-white/[0.06] px-1.5 py-0.5 text-fg">{p.n}</span>}
                    </span>
                  </button>
                );
              })}
            </div>
          </Card>

          {/* detail */}
          <div className="min-w-0 space-y-6">
            {pair ? (
              <>
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <div className="text-xs text-faint">{METHODS[method]} · {w.window_id}</div>
                    <h2 className="mt-1 text-3xl font-semibold tracking-tight">{pair.etf1} <span className="text-faint">/</span> {pair.etf2}</h2>
                  </div>
                  {pair.same_group ? <Badge tone="pos">Same ETF group</Badge> : <Badge tone="warn">Crosses ETF groups</Badge>}
                </div>
                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  <Stat label="Hedge ratio (beta)" value={num(pair.beta)} sub={`${pair.etf2} +1% → ${pair.etf1} +${num(pair.beta)}%`} />
                  <Stat label="Half-life" value={`${num(pair.half_life, 1)}d`} sub="days for half the gap to close" />
                  <Stat label="Cointegration p" value={num(pair.coint_pvalue, 3)} sub={`needs < ${meta.config.pair_screening.coint_pvalue_max}`} />
                  <Stat label="Mean crossings" value={pair.n_crossings} sub="in the learning year" />
                </div>
                <Card pad={false}>
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-3">
                    <span className="text-sm font-medium">Prices and gap z-score</span>
                    {RUNS[method].length > 1 && (
                      <Segmented size="sm" value={markerRun} onChange={setMarkerRun} options={RUNS[method].map((r) => ({ value: r, label: r === "ml_filtered" ? "Filtered trades" : "All trades" }))} />
                    )}
                  </div>
                  <div className="p-2">
                    {series && series.key === key ? (
                      <PairChart dates={series.dates} p1={series.p1} p2={series.p2} z={series.z} etf1={pair.etf1} etf2={pair.etf2}
                        formationEnd={series.dates.filter((d) => d <= w.formation_end).slice(-1)[0]} trades={markerTrades}
                        bands={{ entry: sig.entry_z, exit: sig.exit_z, stop: sig.stop_z }} />
                    ) : <Skeleton h={560} className="m-2" />}
                  </div>
                </Card>
                <p className="text-sm leading-relaxed text-muted">
                  When z passes ±{sig.entry_z} the gap is unusually wide, so the strategy bets on it closing (triangle, drawn on the signal day;
                  the trade fills at the next open). It exits at the first of: |z| back to {sig.exit_z} (green), |z| reaching {sig.stop_z} (red stop),
                  or {sig.max_hold_days} trading days (grey). The z-score uses only the mean and spread fixed in the shaded learning year.
                  Not every signal becomes a trade: there are {sizing.n_slots} slots, and a pair must come back inside ±{sig.entry_z} before it can trade again.
                </p>

                {runs.map(([r, all]) => {
                  const t = pairTrades(all);
                  return (
                    <Card key={r} pad={false} className="overflow-x-auto">
                      <div className="flex items-center justify-between border-b border-line px-5 py-3">
                        <span className="text-sm font-medium">{RUN_LABEL[r]}</span>
                        <span className="num text-xs text-muted">{t.length} trade{t.length === 1 ? "" : "s"} · net {usd(t.reduce((a, x) => a + x.net_pnl, 0))}</span>
                      </div>
                      {all === null ? <div className="p-5 text-sm text-muted">No saved run for this period (the filter was trained on these years).</div>
                        : t.length === 0 ? <div className="p-5 text-sm text-muted">No trades on this pair in this window.</div> : (
                          <table className="tbl">
                            <thead><tr><th>Entry</th><th>Exit</th><th>Position</th><th>Closed by</th><th className="r">Days</th>{r === "ml_filtered" && <th className="r">Model score</th>}<th className="r">Net P&amp;L</th></tr></thead>
                            <tbody>
                              {t.map((x, i) => (
                                <tr key={i}>
                                  <td className="num">{x.entry_date}</td><td className="num">{x.exit_date}</td>
                                  <td>{x.direction > 0 ? `Long ${x.etf1} / short ${x.etf2}` : `Short ${x.etf1} / long ${x.etf2}`}</td>
                                  <td><Badge tone={x.exit_reason === "converge" ? "pos" : x.exit_reason === "stop" ? "neg" : "neutral"}>{REASON[x.exit_reason] ?? x.exit_reason}</Badge></td>
                                  <td className="r num">{x.holding_days}</td>
                                  {r === "ml_filtered" && <td className="r num">{num(x.prob)}</td>}
                                  <td className={clsx("r num", x.net_pnl >= 0 ? "text-pos" : "text-neg")}>{usd(x.net_pnl)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        )}
                    </Card>
                  );
                })}
                <p className="text-xs text-faint">Each trade is ${sizing.leg_notional.toLocaleString()} long and ${sizing.leg_notional.toLocaleString()} short, after fees and borrow costs (normal costs).</p>
              </>
            ) : pairsFile ? <Card className="text-sm text-muted">No pairs passed the screen for this window and method. Try another window.</Card> : <Skeleton h={600} />}
          </div>
        </div>
      </div>
    </>
  );
}
