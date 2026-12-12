"use client";
import { useMemo, useState } from "react";
import clsx from "clsx";
import { Badge, Callout, Card, PageHeader, Section, Segmented } from "@/components/ui";
import { num } from "@/lib/format";
import screener from "../../../public/data/screener.json";
import meta from "../../../public/data/meta.json";

interface Row { as_of_date: string; window_id: string; etf1: string; etf2: string; group: string; zscore: number; half_life: number; stretched: boolean; last_signal_date: string | null; probability_converges: number | null }
const rows = screener as Row[];
const entry = meta.config.signals.entry_z, stop = meta.config.signals.stop_z;
const groups = [...new Set(rows.map((r) => r.group))].sort();

/** A horizontal gauge from −4 to +4 with the entry and stop zones marked. */
function ZGauge({ z }: { z: number }) {
  const pos = (v: number) => `${((Math.max(-4, Math.min(4, v)) + 4) / 8) * 100}%`;
  return (
    <div className="relative h-2 w-40 rounded-full bg-white/[0.05]">
      <div className="absolute inset-y-0 rounded-full bg-pos/15" style={{ left: pos(entry), right: `calc(100% - ${pos(stop)})` }} />
      <div className="absolute inset-y-0 rounded-full bg-pos/15" style={{ left: pos(-stop), right: `calc(100% - ${pos(-entry)})` }} />
      <div className="absolute inset-y-[-3px] w-px bg-white/20" style={{ left: "50%" }} />
      <div className={clsx("absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-ink", Math.abs(z) > entry ? "bg-warn" : "bg-accent")} style={{ left: pos(z) }} />
    </div>
  );
}

export default function Screener() {
  const [pick, setPick] = useState<string>("all");
  const [only, setOnly] = useState(false);
  const [sortDesc, setSortDesc] = useState(true);
  const view = useMemo(() => rows.filter((r) => (pick === "all" || r.group === pick) && (!only || r.stretched))
    .sort((a, b) => (Math.abs(b.zscore) - Math.abs(a.zscore)) * (sortDesc ? 1 : -1)), [pick, only, sortDesc]);
  const nStretched = rows.filter((r) => r.stretched).length;

  return (
    <>
      <PageHeader eyebrow="Results · Screener" title="The last window, as the screen saw it."
        intro={`The ${rows.length} pairs our method selected for the final trading window (${rows[0].window_id}), and how stretched each gap was on the last day of our frozen data, ${rows[0].as_of_date}.`} />
      <Section title={<span>{nStretched} of {rows.length} gaps are stretched past ±{entry}</span>}
        right={<div className="flex flex-wrap gap-3">
          <Segmented size="sm" value={pick} onChange={setPick} options={[{ value: "all", label: "All groups" }, ...groups.map((g) => ({ value: g, label: g[0].toUpperCase() + g.slice(1) }))]} />
          <Segmented size="sm" value={only ? "s" : "a"} onChange={(v) => setOnly(v === "s")} options={[{ value: "a", label: "All pairs" }, { value: "s", label: "Stretched only" }]} />
        </div>}>
        <Card pad={false} className="overflow-x-auto">
          <table className="tbl">
            <thead><tr>
              <th>Pair</th><th>Group</th>
              <th className="cursor-pointer select-none hover:text-fg" onClick={() => setSortDesc((s) => !s)}>Gap z-score now {sortDesc ? "↓" : "↑"}</th>
              <th className="r">z</th><th className="r">Half-life</th><th>Last signal</th><th className="r">Model score</th>
            </tr></thead>
            <tbody>{view.map((r) => (
              <tr key={r.etf1 + r.etf2}>
                <td className="font-medium">{r.etf1} <span className="text-faint">/</span> {r.etf2}</td>
                <td className="capitalize text-muted">{r.group}</td>
                <td><ZGauge z={r.zscore} /></td>
                <td className={clsx("r num", r.stretched && "font-semibold text-warn")}>{r.zscore > 0 ? "+" : ""}{num(r.zscore)}</td>
                <td className="r num">{num(r.half_life, 1)}d</td>
                <td className="num text-muted">{r.last_signal_date ?? "–"}</td>
                <td className="r">{r.probability_converges == null ? <span className="text-faint">–</span> : <Badge tone={r.probability_converges >= 0.3 ? "accent" : "neutral"}>{num(r.probability_converges)}</Badge>}</td>
              </tr>
            ))}</tbody>
          </table>
        </Card>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <Callout tone="warn" title="A historical snapshot">Prices are frozen at 4 Dec 2026 and no trade can be placed from this page. All positions were closed at the end of each trading window, so this shows what the screen looked like, not orders.</Callout>
          <Callout title="What the model score means">{meta.config.label.display_name} for the most recent signal, not a probability of profit. Blank means no scored signal. The final test found this score close to a coin flip (ROC-AUC 0.51).</Callout>
        </div>
      </Section>
    </>
  );
}
