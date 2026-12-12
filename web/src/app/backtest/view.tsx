"use client";
import { useEffect, useMemo, useState } from "react";
import clsx from "clsx";
import type { EChartsOption } from "echarts";
import Chart from "@/components/Chart";
import { Callout, Card, Label, PageHeader, Section, Segmented, Skeleton } from "@/components/ui";
import {
  loadJson, SPLIT_NAMES, SPLIT_YEARS, STRATEGY_COLORS, STRATEGY_NAMES, STRATEGY_ORDER,
  type EquityFile, type ScoreRow, type SplitKey, type StrategyKey,
} from "@/lib/data";
import { num, pct, tone } from "@/lib/format";
import scoreboardJson from "../../../public/data/scoreboard.json";
import WhatIf from "./whatif";

const board = scoreboardJson as ScoreRow[];
type View = "equity" | "drawdown";
type SortKey = "total_return" | "annual_return" | "sharpe" | "max_drawdown" | "n_trades" | "win_rate" | "t_newey_west";

function drawdown(v: number[]) {
  let peak = -Infinity;
  return v.map((x) => { peak = Math.max(peak, x); return (x / peak - 1) * 100; });
}

export default function BacktestView() {
  const [split, setSplit] = useState<SplitKey>("test");
  const [cost, setCost] = useState<1 | 2 | 4>(1);
  const [view, setView] = useState<View>("equity");
  const [hidden, setHidden] = useState<Set<StrategyKey>>(new Set());
  const [curves, setCurves] = useState<Partial<Record<StrategyKey, EquityFile>> | null>(null);
  const [sort, setSort] = useState<{ k: SortKey; desc: boolean } | null>(null);

  useEffect(() => {
    let live = true;
    setCurves(null);
    Promise.all(STRATEGY_ORDER.map((s) => loadJson<EquityFile>(`equity/${s}_${split}_${cost}x.json`).then((f) => [s, f] as const).catch(() => [s, null] as const)))
      .then((all) => { if (live) setCurves(Object.fromEntries(all.filter(([, f]) => f)) as Record<StrategyKey, EquityFile>); });
    return () => { live = false; };
  }, [split, cost]);

  const rows = useMemo(() => {
    const r = STRATEGY_ORDER.map((s) => board.find((b) => b.strategy === s && b.split === split && b.cost_mult === cost)).filter(Boolean) as ScoreRow[];
    if (!sort) return r;
    return [...r].sort((a, b) => ((a[sort.k] ?? -1e9) - (b[sort.k] ?? -1e9)) * (sort.desc ? -1 : 1));
  }, [split, cost, sort]);

  const option = useMemo<EChartsOption | null>(() => {
    if (!curves) return null;
    const series = STRATEGY_ORDER.filter((s) => curves[s]).map((s) => {
      const f = curves[s]!;
      const vals = view === "equity" ? f.equity : drawdown(f.equity);
      const ours = s === "ml_filtered";
      return {
        name: STRATEGY_NAMES[s], type: "line" as const, showSymbol: false, sampling: "lttb" as const,
        data: f.dates.map((d, i) => [d, +vals[i].toFixed(2)]),
        lineStyle: { width: ours ? 2.6 : 1.5, color: STRATEGY_COLORS[s], opacity: hidden.has(s) ? 0 : 1 },
        itemStyle: { color: STRATEGY_COLORS[s] },
        z: ours ? 10 : 2,
        emphasis: { focus: "series" as const },
        areaStyle: ours && view === "equity" ? { color: { type: "linear" as const, x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: "rgba(91,140,255,0.18)" }, { offset: 1, color: "rgba(91,140,255,0)" }] }, origin: "auto" as const } : undefined,
        ...(s === "cash" && view === "equity" ? { lineStyle: { width: 1, type: "dashed" as const, color: STRATEGY_COLORS.cash } } : {}),
      };
    }).filter((s) => !hidden.has(STRATEGY_ORDER.find((k) => STRATEGY_NAMES[k] === s.name)!));
    return {
      grid: { left: 64, right: 24, top: 24, bottom: 80 },
      tooltip: {
        trigger: "axis",
        valueFormatter: (v) => (view === "equity" ? `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}` : `${Number(v).toFixed(2)}%`),
      },
      xAxis: { type: "time" },
      yAxis: {
        type: "value", scale: true,
        axisLabel: { formatter: (v: number) => (view === "equity" ? `$${(v / 1000).toFixed(1)}k` : `${v.toFixed(0)}%`) },
      },
      dataZoom: [{ type: "inside" }, { type: "slider", height: 24, bottom: 18 }],
      series,
    };
  }, [curves, view, hidden]);

  const stress = useMemo<EChartsOption>(() => {
    const s = STRATEGY_ORDER.filter((k) => k !== "cash");
    return {
      grid: { left: 56, right: 16, top: 30, bottom: 36 },
      legend: { top: 0, right: 0 },
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v) => `${Number(v).toFixed(2)}%` },
      xAxis: { type: "category", data: s.map((k) => STRATEGY_NAMES[k]) },
      yAxis: { type: "value", axisLabel: { formatter: "{value}%" } },
      series: ([1, 2, 4] as const).map((m, i) => ({
        name: m === 1 ? "Normal costs" : `${m}x costs`, type: "bar" as const, barGap: "15%", barMaxWidth: 28,
        itemStyle: { borderRadius: [4, 4, 0, 0], color: ["#5b8cff", "#8b5cf6", "#f87171"][i], opacity: [1, 0.85, 0.75][i] },
        data: s.map((k) => {
          const r = board.find((b) => b.strategy === k && b.split === split && b.cost_mult === m);
          return r ? +(r.total_return * 100).toFixed(2) : null;
        }),
      })),
    };
  }, [split]);

  const mlMissing = split === "train" || (split === "val" && cost !== 1);
  const toggle = (s: StrategyKey) => setHidden((h) => { const n = new Set(h); if (n.has(s)) n.delete(s); else n.add(s); return n; });
  const th = (k: SortKey, label: string) => (
    <th className="r cursor-pointer select-none hover:text-fg" onClick={() => setSort((s) => (s?.k === k ? { k, desc: !s.desc } : { k, desc: true }))}>
      {label}{sort?.k === k ? (sort.desc ? " ↓" : " ↑") : ""}
    </th>
  );
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.total_return)), 0.0001);

  return (
    <>
      <PageHeader
        eyebrow="Results · Backtest"
        title="Five strategies, one backtester."
        intro="Every strategy is replayed through the same engine with the same rules: a $10,000 account, 10 slots of $1,000 a side, signals at the close and fills at the next open, 0.05% fees per leg and a 1% a year borrow fee on shorts."
      />

      <Section
        title="Account value over time"
        desc="Drag the slider or scroll on the chart to zoom. Click a strategy below to hide or show it."
        right={
          <div className="flex flex-wrap gap-3">
            <div><Label>Period</Label><Segmented value={split} onChange={setSplit} options={(["train", "val", "test"] as SplitKey[]).map((s) => ({ value: s, label: SPLIT_NAMES[s] }))} /></div>
            <div><Label>Costs</Label><Segmented value={cost} onChange={setCost} options={[{ value: 1, label: "1x" }, { value: 2, label: "2x" }, { value: 4, label: "4x" }]} /></div>
            <div><Label>Show</Label><Segmented value={view} onChange={setView} options={[{ value: "equity", label: "Equity" }, { value: "drawdown", label: "Drawdown" }]} /></div>
          </div>
        }
      >
        <Card pad={false} className="overflow-hidden">
          <div className="flex flex-wrap items-center gap-2 border-b border-line px-5 py-3">
            {STRATEGY_ORDER.map((s) => {
              const has = !!curves?.[s];
              return (
                <button key={s} disabled={!has} onClick={() => toggle(s)}
                  className={clsx("flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs transition",
                    !has ? "cursor-not-allowed border-transparent text-faint line-through" : hidden.has(s) ? "border-line text-faint" : "border-line-strong bg-white/[0.04] text-fg")}>
                  <span className="h-2 w-2 rounded-full" style={{ background: has && !hidden.has(s) ? STRATEGY_COLORS[s] : "#3a3f4b" }} />
                  {STRATEGY_NAMES[s]}
                </button>
              );
            })}
            <span className="ml-auto text-xs text-faint">{SPLIT_NAMES[split]} · {SPLIT_YEARS[split]} · {cost === 1 ? "normal costs" : `${cost}x costs`}</span>
          </div>
          <div className="px-2 pt-2">{option ? <Chart option={option} height={440} /> : <Skeleton h={440} className="m-3" />}</div>
        </Card>
        {mlMissing && (
          <p className="mt-3 text-sm text-faint">
            The ML-filter line is missing here because the filter was trained on these years (train) or only saved at normal cost
            (validation). It exists for validation at normal cost and for every cost level in the final test.
          </p>
        )}
      </Section>

      <Section title="Scoreboard" desc="Click a column to sort. t-stat and p-value ask whether the average daily return is really different from zero (Newey-West, allowing for linked neighbouring days).">
        <Card pad={false} className="overflow-x-auto">
          <table className="tbl">
            <thead>
              <tr>
                <th>Strategy</th>
                {th("total_return", "Total return")}
                {th("annual_return", "Per year")}
                {th("sharpe", "Sharpe")}
                {th("max_drawdown", "Max drawdown")}
                {th("n_trades", "Trades")}
                {th("win_rate", "Win rate")}
                {th("t_newey_west", "t-stat")}
                <th className="r">p-value</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.strategy} className={r.strategy === "ml_filtered" ? "bg-accent/[0.05]" : ""}>
                  <td>
                    <div className="flex items-center gap-2.5 font-medium">
                      <span className="h-2 w-2 rounded-full" style={{ background: STRATEGY_COLORS[r.strategy] }} />
                      {STRATEGY_NAMES[r.strategy]}
                    </div>
                  </td>
                  <td className="r">
                    <div className="flex items-center justify-end gap-3">
                      <div className="relative hidden h-1.5 w-20 rounded-full bg-white/[0.05] md:block">
                        <div className={clsx("absolute top-0 h-1.5 rounded-full", r.total_return >= 0 ? "left-1/2 bg-pos/70" : "right-1/2 bg-neg/70")}
                          style={{ width: `${(Math.abs(r.total_return) / maxAbs) * 50}%` }} />
                      </div>
                      <span className={clsx("num", tone(r.total_return))}>{pct(r.total_return)}</span>
                    </div>
                  </td>
                  <td className={clsx("r num", tone(r.annual_return))}>{pct(r.annual_return)}</td>
                  <td className="r num">{num(r.sharpe)}</td>
                  <td className={clsx("r num", r.max_drawdown < 0 ? "text-neg/90" : "text-muted")}>{pct(r.max_drawdown)}</td>
                  <td className="r num">{r.n_trades}</td>
                  <td className="r num">{r.win_rate === null ? "n/a" : pct(r.win_rate, 0, false)}</td>
                  <td className={clsx("r num", r.t_newey_west !== null && Math.abs(r.t_newey_west) >= 2 ? "font-semibold text-warn" : "")}>{num(r.t_newey_west)}</td>
                  <td className="r num text-muted">{r.p_newey_west === null ? "n/a" : r.p_newey_west < 0.001 ? "<0.001" : num(r.p_newey_west, 3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <div className="mt-5">
          <Callout title="Is any result more than luck?">
            No. No strategy&apos;s average daily return is significantly above zero in any period: every positive t-stat is below 1.
            The only significant results are losses. Distance loses reliably in every period because its near-twin pairs, like SPY
            and IVV, can&apos;t cover their fees. Over Y years, t ≈ Sharpe × √Y, so even a Sharpe of 0.5 over three years is only t ≈ 0.9.
          </Callout>
        </div>
      </Section>

      <Section title="Do costs kill it?" desc={`Total return over the ${SPLIT_NAMES[split].toLowerCase()} years at normal, double and quadruple costs. Pairs trading earns many small gaps, so fees matter a lot.`}>
        <Card><Chart option={stress} height={340} /></Card>
      </Section>

      <WhatIf />
    </>
  );
}
