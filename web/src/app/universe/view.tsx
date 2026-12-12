"use client";
import { useEffect, useMemo, useState } from "react";
import clsx from "clsx";
import type { EChartsOption } from "echarts";
import Chart from "@/components/Chart";
import { Callout, Card, Label, PageHeader, Section, Segmented, Skeleton, Stat } from "@/components/ui";
import { useJson } from "@/lib/data";
import { fmtDate } from "@/lib/format";
import meta from "../../../public/data/meta.json";

type Clusterer = "optics" | "dbscan" | "kmeans";
const CLUSTERERS: Record<Clusterer, string> = { optics: "OPTICS (ours)", dbscan: "DBSCAN", kmeans: "k-means (k=10)" };
const PALETTE = ["#5b8cff", "#f59e5b", "#34d399", "#f472b6", "#a78bfa", "#22d3ee", "#facc15", "#fb7185", "#4ade80", "#c084fc", "#38bdf8", "#fdba74"];
const NOISE = "#3f4552";
const colour = (c: number) => (c < 0 ? NOISE : PALETTE[c % PALETTE.length]);

interface UniFile {
  window_id: string; explained_variance: number[];
  points: { ticker: string; group: string; pc1: number; pc2: number }[];
  clusters: Record<Clusterer, Record<string, number>>;
  tables: Record<Clusterer, { cluster_id: number; n_etfs: number; etfs: string; ml_pairs: number }[]>;
  tests: { method: string; n_coint_tests: number; n_selected: number; expected_false_passes_at_5pct: number | null }[];
}
interface CorrFile { tickers: string[]; matrix: number[][]; orders: Record<Clusterer, string[]> }

export default function Universe() {
  const [idx, setIdx] = useState(18);
  const [cl, setCl] = useState<Clusterer>("optics");
  const [focus, setFocus] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const w = meta.windows[idx];
  const u = useJson<UniFile>(`universe/${w.window_id}.json`);
  const corr = useJson<CorrFile>(`corr/${w.window_id}.json`);

  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => setIdx((i) => (i + 1) % meta.windows.length), 1400);
    return () => clearInterval(t);
  }, [playing]);

  const focusCluster = focus && u ? u.clusters[cl][focus] : null;
  const option = useMemo<EChartsOption | null>(() => {
    if (!u) return null;
    const ids = [...new Set(Object.values(u.clusters[cl]))].sort((a, b) => a - b);
    return {
      grid: { left: 50, right: 24, top: 20, bottom: 50 },
      tooltip: {
        trigger: "item",
        formatter: (p: unknown) => {
          const d = (p as { data: { t: string; g: string; c: number } }).data;
          return `<b>${d.t}</b><br/><span style="color:#8b91a0">ETF group</span> ${d.g}<br/><span style="color:#8b91a0">Cluster</span> ${d.c < 0 ? "none" : d.c}`;
        },
      },
      xAxis: { type: "value", name: "Theme 1 (≈ whole market)", nameLocation: "middle", nameGap: 30, nameTextStyle: { color: "#5b6170" }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.04)" } } },
      yAxis: { type: "value", name: "Theme 2", nameLocation: "middle", nameGap: 34, nameTextStyle: { color: "#5b6170" } },
      dataZoom: [{ type: "inside", xAxisIndex: 0, filterMode: "none" }, { type: "inside", yAxisIndex: 0, filterMode: "none" }],
      animationDurationUpdate: 900,
      series: ids.map((c) => ({
        name: c < 0 ? "No group" : `Cluster ${c}`, type: "scatter" as const,
        symbolSize: c < 0 ? 8 : 13,
        universalTransition: true,
        data: u.points.filter((p) => u.clusters[cl][p.ticker] === c).map((p) => {
          const dim = focusCluster !== null && focusCluster !== undefined && (c !== focusCluster || focusCluster < 0) && p.ticker !== focus;
          return {
            value: [p.pc1, p.pc2], t: p.ticker, g: p.group, c, id: p.ticker,
            itemStyle: { color: colour(c), opacity: dim ? 0.12 : c < 0 ? 0.6 : 0.95, borderColor: p.ticker === focus ? "#fff" : "rgba(0,0,0,0.6)", borderWidth: p.ticker === focus ? 2 : 0.5 },
            label: { show: !dim, formatter: p.ticker, position: "top" as const, color: c < 0 ? "#5b6170" : "#c3c8d4", fontSize: 9 },
          };
        }),
      })),
    };
  }, [u, cl, focus, focusCluster]);

  const heat = useMemo<EChartsOption | null>(() => {
    if (!corr) return null;
    const order = corr.orders[cl];
    const pos = Object.fromEntries(corr.tickers.map((t, i) => [t, i]));
    const data: [number, number, number][] = [];
    order.forEach((a, i) => order.forEach((b, j) => data.push([j, i, corr.matrix[pos[a]][pos[b]]])));
    return {
      grid: { left: 52, right: 80, top: 10, bottom: 52 },
      tooltip: { formatter: (p: unknown) => { const v = (p as { value: [number, number, number] }).value; return `<b>${order[v[1]]} × ${order[v[0]]}</b><br/>Correlation ${v[2].toFixed(2)}`; } },
      xAxis: { type: "category", data: order, axisLabel: { fontSize: 7, rotate: 90, interval: 0 }, splitArea: { show: false } },
      yAxis: { type: "category", data: order, axisLabel: { fontSize: 7, interval: 0 }, inverse: true },
      visualMap: { min: -1, max: 1, calculable: true, orient: "vertical", right: 0, top: "middle", itemHeight: 220, textStyle: { color: "#8b91a0" },
        inRange: { color: ["#2563eb", "#1e293b", "#0b0d13", "#7f1d1d", "#ef4444", "#fecaca"] } },
      series: [{ type: "heatmap", data, progressive: 0, emphasis: { itemStyle: { borderColor: "#fff", borderWidth: 1 } } }],
      animation: false,
    };
  }, [corr, cl]);

  const nClusters = u ? new Set(Object.values(u.clusters[cl]).filter((c) => c >= 0)).size : 0;
  const nNoise = u ? Object.values(u.clusters[cl]).filter((c) => c < 0).length : 0;
  const evr = u?.explained_variance ?? [];
  const ml = u?.tests.find((t) => t.method === "ml");
  const co = u?.tests.find((t) => t.method === "coint");
  const table = u?.tables[cl] ?? [];

  return (
    <>
      <PageHeader eyebrow="Research · Universe map" title="Where 100 ETFs sit, and who they group with."
        intro="Each dot is one ETF, placed by how its daily returns behaved during a 12-month learning window. ETFs that behave alike land close together, and the clustering step groups them. We only look for pairs inside a group." />

      <div className="mx-auto max-w-7xl px-6 py-10">
        <Card>
          <div className="flex flex-wrap items-end gap-6">
            <div className="min-w-[280px] flex-1">
              <div className="mb-2 flex items-baseline justify-between">
                <Label>Learning window</Label>
                <span className="num text-sm"><span className="font-semibold text-fg">{w.window_id}</span> <span className="text-muted">· {fmtDate(w.formation_start, { month: "short", year: "numeric" })} – {fmtDate(w.formation_end, { month: "short", year: "numeric" })}</span></span>
              </div>
              <div className="flex items-center gap-3">
                <button onClick={() => setPlaying((p) => !p)} aria-label={playing ? "Pause" : "Play through the windows"}
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-line-strong bg-white/[0.04] text-fg transition hover:bg-white/[0.08]">
                  {playing ? <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><rect x="2" y="1" width="3" height="10" rx="1" /><rect x="7" y="1" width="3" height="10" rx="1" /></svg>
                    : <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor"><path d="M3 1.5v9l7.5-4.5z" /></svg>}
                </button>
                <input type="range" min={0} max={meta.windows.length - 1} value={idx} onChange={(e) => { setIdx(+e.target.value); setPlaying(false); }} className="w-full" />
              </div>
            </div>
            <div><Label>Clustering method</Label><Segmented value={cl} onChange={setCl} options={(Object.keys(CLUSTERERS) as Clusterer[]).map((c) => ({ value: c, label: CLUSTERERS[c] }))} /></div>
          </div>
        </Card>

        <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="ETFs with a full year" value={u?.points.length ?? "…"} />
          <Stat label="Groups found" value={u ? nClusters : "…"} />
          <Stat label="In no group (grey)" value={u ? nNoise : "…"} sub="never paired" />
          <Stat label={`Movement explained by ${evr.length} themes`} value={evr.length ? `${Math.round(evr.reduce((a, b) => a + b, 0) * 100)}%` : "…"} />
        </div>

        <div className="mt-4 grid gap-4 lg:grid-cols-[1fr_320px]">
          <Card pad={false} className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-line px-5 py-3 text-sm">
              <span className="font-medium">PCA fingerprint map</span>
              <span className="text-xs text-faint">Scroll to zoom · click an ETF to highlight its group</span>
            </div>
            <div className="p-2">{option ? <Chart option={option} height={560} notMerge={false} onEvents={{ click: (p) => { const t = (p as { data?: { t?: string } }).data?.t; setFocus((f) => (t && f !== t ? t : null)); } }} /> : <Skeleton h={560} />}</div>
          </Card>
          <Card className="max-h-[618px] overflow-y-auto">
            <Label>Groups in {w.window_id}</Label>
            <div className="space-y-2">
              {table.map((g) => {
                const active = focusCluster === g.cluster_id;
                return (
                  <button key={g.cluster_id} onClick={() => setFocus(active ? null : g.etfs.split(", ")[0])}
                    className={clsx("w-full rounded-xl border p-3 text-left transition", active ? "border-accent/50 bg-accent/[0.07]" : "border-line hover:border-line-strong")}>
                    <div className="flex items-center justify-between text-sm">
                      <span className="flex items-center gap-2 font-medium"><span className="h-2.5 w-2.5 rounded-full" style={{ background: colour(g.cluster_id) }} />{g.cluster_id < 0 ? "No group" : `Cluster ${g.cluster_id}`}</span>
                      <span className="num text-xs text-muted">{g.n_etfs} ETFs{g.cluster_id >= 0 ? ` · ${g.ml_pairs} pairs` : ""}</span>
                    </div>
                    <div className="mt-1.5 text-xs leading-relaxed text-faint">{g.etfs}</div>
                  </button>
                );
              })}
            </div>
          </Card>
        </div>
        {evr.length >= 2 && (
          <p className="mt-3 text-sm text-faint">
            The map shows the first two of {evr.length} themes ({Math.round(evr[0] * 100)}% and {Math.round(evr[1] * 100)}% of daily movement).
            Clustering used all {evr.length}, so two dots can look close here but sit in different groups.
          </p>
        )}
      </div>

      {ml && co && (
        <Section title="Why bother grouping?" desc="Every cointegration test at a 5% bar has a 1-in-20 chance of passing by luck. Fewer tests means fewer flukes.">
          <div className="grid gap-4 md:grid-cols-3">
            <Stat label="Tests if we tried every pair" value={co.n_coint_tests.toLocaleString()} sub={`≈ ${Math.round(co.expected_false_passes_at_5pct ?? 0)} would pass by luck`} />
            <Stat label="Tests inside OPTICS groups" value={ml.n_coint_tests.toLocaleString()} valueClass="text-accent" sub={`≈ ${Math.round(ml.expected_false_passes_at_5pct ?? 0)} would pass by luck`} />
            <Stat label="Pairs kept in this window" value={ml.n_selected} sub="after all four screening rules" />
          </div>
        </Section>
      )}

      <div id="heatmap">
        <Section title="Correlation heatmap" desc="How closely every two ETFs' daily returns moved during the learning window. ETFs are sorted by group, so the red blocks along the diagonal are the groups we search for pairs.">
          <Card>{heat ? <Chart option={heat} height={680} /> : <Skeleton h={680} />}</Card>
          <div className="mt-5">
            <Callout tone="warn" title="Correlation is not cointegration">
              Two ETFs can move the same way every day and still drift apart over months. That is why the screen also runs a cointegration
              test, which checks that the gap between them keeps coming back.
            </Callout>
          </div>
        </Section>
      </div>
    </>
  );
}
