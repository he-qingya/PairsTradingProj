"use client";
/* Prices (both rebased to 100) on top, the gap's z-score below, with the entry, exit and stop bands,
   the formation period shaded and every trade marked. Used by the Pair explorer and the Pair lab. */
import type { EChartsOption } from "echarts";
import Chart from "./Chart";

export interface ChartTrade {
  signal_date: string; exit_signal_date: string; exit_reason: string; net_pnl: number; direction: number;
}
export const REASON: Record<string, string> = {
  converge: "Gap closed", stop: "Stop-loss", timeout: "Time limit", window_end: "Window ended",
};
const REASON_COLOR: Record<string, string> = { converge: "#34d399", stop: "#f87171", timeout: "#8b91a0", window_end: "#8b91a0" };

export default function PairChart({ dates, p1, p2, z, etf1, etf2, formationEnd, trades, bands, height = 560 }: {
  dates: string[]; p1: number[]; p2: number[]; z: (number | null)[]; etf1: string; etf2: string;
  formationEnd: string; trades: ChartTrade[]; bands: { entry: number; exit: number; stop: number }; height?: number;
}) {
  const zAt = (d: string) => { const i = dates.indexOf(d); return i >= 0 ? z[i] : null; };
  const line = (y: number, c: string) => ({ yAxis: y, lineStyle: { color: c, type: "dashed" as const, opacity: 0.6 }, label: { show: false } });
  const option: EChartsOption = {
    axisPointer: { link: [{ xAxisIndex: "all" }] },
    tooltip: { trigger: "axis", axisPointer: { type: "cross", label: { backgroundColor: "#1b2030" } } },
    legend: { top: 0, left: 0, data: [etf1, etf2, "z-score", "Entry", "Exit"] },
    grid: [{ left: 56, right: 24, top: 40, height: "34%" }, { left: 56, right: 24, top: "53%", bottom: 72 }],
    xAxis: [
      { type: "category", data: dates, boundaryGap: false, axisLabel: { show: false }, gridIndex: 0 },
      { type: "category", data: dates, boundaryGap: false, gridIndex: 1, axisLabel: { formatter: (v: string) => v.slice(0, 7) } },
    ],
    yAxis: [
      { type: "value", scale: true, gridIndex: 0, name: "Price (start = 100)", nameTextStyle: { color: "#5b6170", align: "left" } },
      { type: "value", gridIndex: 1, min: (v: { min: number }) => Math.min(-4, Math.floor(v.min)), max: (v: { max: number }) => Math.max(4, Math.ceil(v.max)), name: "z-score", nameTextStyle: { color: "#5b6170", align: "left" } },
    ],
    dataZoom: [{ type: "inside", xAxisIndex: [0, 1] }, { type: "slider", xAxisIndex: [0, 1], height: 22, bottom: 16 }],
    series: [
      { name: etf1, type: "line", showSymbol: false, data: p1, xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1.6, color: "#5b8cff" }, itemStyle: { color: "#5b8cff" },
        markArea: { silent: true, itemStyle: { color: "rgba(255,255,255,0.035)" }, data: [[{ xAxis: dates[0], name: "Learning period" }, { xAxis: formationEnd }]], label: { color: "#5b6170", fontSize: 11, position: "insideTopLeft" } } },
      { name: etf2, type: "line", showSymbol: false, data: p2, xAxisIndex: 0, yAxisIndex: 0, lineStyle: { width: 1.6, color: "#f59e5b" }, itemStyle: { color: "#f59e5b" } },
      { name: "z-score", type: "line", showSymbol: false, data: z, xAxisIndex: 1, yAxisIndex: 1, lineStyle: { width: 1.4, color: "#d6dae3" }, itemStyle: { color: "#d6dae3" },
        markArea: { silent: true, itemStyle: { color: "rgba(255,255,255,0.035)" }, data: [[{ xAxis: dates[0] }, { xAxis: formationEnd }]] },
        markLine: { silent: true, symbol: "none", data: [
          line(bands.entry, "#34d399"), line(-bands.entry, "#34d399"), line(bands.exit, "#8b91a0"), line(-bands.exit, "#8b91a0"),
          line(bands.stop, "#f87171"), line(-bands.stop, "#f87171"),
        ] } },
      { name: "Entry", type: "scatter", xAxisIndex: 1, yAxisIndex: 1, symbol: "triangle", symbolSize: 11, itemStyle: { color: "#34d399" }, z: 20,
        data: trades.map((t) => ({ value: [t.signal_date, zAt(t.signal_date)], t })),
        tooltip: { trigger: "item", formatter: (p: unknown) => { const t = (p as { data: { t: ChartTrade } }).data.t; return `<b>Entry signal</b> ${t.signal_date}<br/>${t.direction > 0 ? `Long ${etf1}, short ${etf2}` : `Short ${etf1}, long ${etf2}`}`; } } },
      { name: "Exit", type: "scatter", xAxisIndex: 1, yAxisIndex: 1, symbol: "diamond", symbolSize: 10, z: 20,
        data: trades.map((t) => ({ value: [t.exit_signal_date, zAt(t.exit_signal_date)], t, itemStyle: { color: REASON_COLOR[t.exit_reason] ?? "#eceef3" } })),
        itemStyle: { color: "#eceef3" },
        tooltip: { trigger: "item", formatter: (p: unknown) => { const t = (p as { data: { t: ChartTrade } }).data.t; return `<b>${REASON[t.exit_reason] ?? t.exit_reason}</b> ${t.exit_signal_date}<br/>Net P&L <b style="color:${t.net_pnl >= 0 ? "#34d399" : "#f87171"}">${t.net_pnl >= 0 ? "+" : "−"}$${Math.abs(t.net_pnl).toFixed(2)}</b>`; } } },
    ],
  };
  return <Chart option={option} height={height} />;
}
