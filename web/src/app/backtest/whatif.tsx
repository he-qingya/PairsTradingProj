"use client";
import { useState } from "react";
import type { EChartsOption } from "echarts";
import Chart from "@/components/Chart";
import { Card, Label, Section, Segmented, Stat } from "@/components/ui";
import { api, EngineBadge, useEngine } from "@/lib/api";
import { loadJson, type EquityFile } from "@/lib/data";
import { num, pct, tone } from "@/lib/format";
import meta from "../../../public/data/meta.json";

type Method = "ml" | "coint" | "distance";
interface WhatIfResult { dates: string[]; equity: number[]; metrics: Record<string, number> }

const sig = meta.config.signals;

function Slider({ label, value, set, min, max, step, fmt }: {
  label: string; value: number; set: (v: number) => void; min: number; max: number; step: number; fmt: (v: number) => string;
}) {
  return (
    <div>
      <div className="mb-2 flex items-baseline justify-between">
        <span className="text-sm text-muted">{label}</span>
        <span className="num text-sm font-semibold text-fg">{fmt(value)}</span>
      </div>
      <input type="range" className="w-full" min={min} max={max} step={step} value={value} onChange={(e) => set(+e.target.value)} />
    </div>
  );
}

export default function WhatIf() {
  const engine = useEngine();
  const [method, setMethod] = useState<Method>("ml");
  const [split, setSplit] = useState<"train" | "val">("val");
  const [cost, setCost] = useState(1);
  const [entry, setEntry] = useState(sig.entry_z);
  const [exit, setExit] = useState(sig.exit_z);
  const [stop, setStop] = useState(sig.stop_z);
  const [hold, setHold] = useState(sig.max_hold_days);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [res, setRes] = useState<{ r: WhatIfResult; base: EquityFile | null } | null>(null);

  const invalid = exit >= entry || stop <= entry;
  const run = async () => {
    setBusy(true); setErr(null);
    try {
      const r = await api<WhatIfResult>("/what-if", { method, split, cost_mult: cost, entry_z: entry, exit_z: exit, stop_z: stop, max_hold_days: hold });
      const base = await loadJson<EquityFile>(`equity/${method === "ml" ? "ml_nofilter" : method}_${split}_1x.json`).catch(() => null);
      setRes({ r, base });
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };

  const option: EChartsOption | null = res && {
    grid: { left: 64, right: 20, top: 36, bottom: 40 },
    legend: { top: 0, left: 0 },
    tooltip: { trigger: "axis", valueFormatter: (v) => `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}` },
    xAxis: { type: "time" },
    yAxis: { type: "value", scale: true, axisLabel: { formatter: (v: number) => `$${(v / 1000).toFixed(1)}k` } },
    series: [
      ...(res.base ? [{ name: "Frozen rules, normal costs", type: "line" as const, showSymbol: false, data: res.base.dates.map((d, i) => [d, res.base!.equity[i]]), lineStyle: { color: "#8b91a0", type: "dashed" as const, width: 1.4 }, itemStyle: { color: "#8b91a0" } }] : []),
      { name: "Your rules", type: "line" as const, showSymbol: false, data: res.r.dates.map((d, i) => [d, res.r.equity[i]]), lineStyle: { color: "#5b8cff", width: 2.4 }, itemStyle: { color: "#5b8cff" } },
    ],
  };

  return (
    <div id="what-if">
      <Section
        kicker="Live engine"
        title="What if we had picked different rules?"
        desc="Move the sliders and our real Python backtester replays the training or validation years with your rules. Nothing is saved and the test years stay locked. It also shows why we froze the rules first: try enough settings and one will look good by luck."
        right={<EngineBadge state={engine} />}
      >
        <div className="grid gap-4 lg:grid-cols-[360px_1fr]">
          <Card className="space-y-6">
            <div>
              <Label>Pairs</Label>
              <Segmented size="sm" value={method} onChange={setMethod} options={[{ value: "ml", label: "ML pairs" }, { value: "coint", label: "Cointegration" }, { value: "distance", label: "Distance" }]} />
            </div>
            <div className="flex gap-6">
              <div><Label>Years</Label><Segmented size="sm" value={split} onChange={setSplit} options={[{ value: "val", label: "2021–23" }, { value: "train", label: "2012–20" }]} /></div>
              <div><Label>Costs</Label><Segmented size="sm" value={cost} onChange={setCost} options={[0, 0.5, 1, 2, 4].map((c) => ({ value: c, label: `${c}x` }))} /></div>
            </div>
            <Slider label="Enter when |z| passes" value={entry} set={setEntry} min={1} max={3} step={0.25} fmt={(v) => v.toFixed(2)} />
            <Slider label="Take profit when |z| is back under" value={exit} set={setExit} min={0} max={1.5} step={0.25} fmt={(v) => v.toFixed(2)} />
            <Slider label="Stop loss when |z| reaches" value={stop} set={setStop} min={2.5} max={6} step={0.25} fmt={(v) => v.toFixed(2)} />
            <Slider label="Give up after" value={hold} set={setHold} min={5} max={60} step={5} fmt={(v) => `${v} days`} />
            {invalid && <p className="text-xs text-neg">Rules must satisfy: take-profit &lt; entry &lt; stop.</p>}
            <button onClick={run} disabled={busy || invalid || engine !== "online"}
              className="w-full rounded-xl bg-white py-3 text-sm font-medium text-black transition hover:bg-white/90 disabled:cursor-not-allowed disabled:opacity-40">
              {busy ? "Replaying the backtest…" : "Run what-if"}
            </button>
            {engine === "offline" && <p className="text-xs text-faint">The live engine is unreachable right now. Every frozen result on this page still works.</p>}
          </Card>
          <div className="space-y-4">
            {err && <Card className="border-neg/40 text-sm text-neg">{err}</Card>}
            {res ? (
              <>
                <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
                  <Stat label="Total return" value={pct(res.r.metrics.total_return)} valueClass={tone(res.r.metrics.total_return)} />
                  <Stat label="Sharpe" value={num(res.r.metrics.sharpe)} />
                  <Stat label="Max drawdown" value={pct(res.r.metrics.max_drawdown)} valueClass="text-neg" />
                  <Stat label="Trades" value={res.r.metrics.n_trades} />
                </div>
                <Card>{option && <Chart option={option} height={330} />}</Card>
                <p className="text-xs text-faint">Exploration on past years only. A better number here is not evidence: it was found by searching on the same data it is scored on.</p>
              </>
            ) : (
              <Card className="flex h-full min-h-[380px] flex-col items-center justify-center text-center">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-line-strong bg-white/[0.03] text-accent">
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7"><path d="M4 18 9 12l4 3 7-9" strokeLinecap="round" strokeLinejoin="round" /></svg>
                </div>
                <div className="mt-4 font-medium">Set your rules and run</div>
                <p className="mt-1 max-w-sm text-sm text-muted">The frozen rules are entry {sig.entry_z}, exit {sig.exit_z}, stop {sig.stop_z} and a {sig.max_hold_days}-day limit. Change any of them to see the effect.</p>
              </Card>
            )}
          </div>
        </div>
      </Section>
    </div>
  );
}
