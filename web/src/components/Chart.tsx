"use client";
/* One ECharts wrapper so every chart on the site shares the same dark theme, fonts and tooltip style. */
import ReactEChartsCore from "echarts-for-react/lib/core";
import * as echarts from "echarts/core";
import { BarChart, HeatmapChart, LineChart, ScatterChart } from "echarts/charts";
import {
  DataZoomComponent, GridComponent, LegendComponent, MarkAreaComponent, MarkLineComponent, MarkPointComponent,
  TooltipComponent, VisualMapComponent, AxisPointerComponent, TitleComponent, GraphicComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
import type { EChartsOption } from "echarts";

echarts.use([
  BarChart, HeatmapChart, LineChart, ScatterChart, DataZoomComponent, GridComponent, LegendComponent,
  MarkAreaComponent, MarkLineComponent, MarkPointComponent, TooltipComponent, VisualMapComponent,
  AxisPointerComponent, TitleComponent, GraphicComponent, CanvasRenderer,
]);

const AXIS = "#2a2f3b";
const LABEL = "#8b91a0";

echarts.registerTheme("pairs-dark", {
  backgroundColor: "transparent",
  textStyle: { fontFamily: "var(--font-geist-sans), Inter, system-ui, sans-serif", color: LABEL },
  color: ["#5b8cff", "#a5c0ff", "#f59e5b", "#b78cff", "#6b7280", "#34d399", "#f87171", "#fbbf24"],
  categoryAxis: {
    axisLine: { lineStyle: { color: AXIS } }, axisTick: { show: false },
    axisLabel: { color: LABEL, fontSize: 11 }, splitLine: { show: false },
  },
  valueAxis: {
    axisLine: { show: false }, axisTick: { show: false },
    axisLabel: { color: LABEL, fontSize: 11 }, splitLine: { lineStyle: { color: "rgba(255,255,255,0.05)" } },
  },
  timeAxis: {
    axisLine: { lineStyle: { color: AXIS } }, axisTick: { show: false },
    axisLabel: { color: LABEL, fontSize: 11 }, splitLine: { show: false },
  },
  legend: { textStyle: { color: "#c3c8d4", fontSize: 12 }, icon: "roundRect", itemWidth: 12, itemHeight: 4, itemGap: 18 },
  tooltip: {
    backgroundColor: "rgba(12,14,20,0.96)", borderColor: "rgba(255,255,255,0.10)", borderWidth: 1,
    textStyle: { color: "#eceef3", fontSize: 12 }, extraCssText: "border-radius:10px;box-shadow:0 12px 40px rgba(0,0,0,.5);backdrop-filter:blur(6px);",
    axisPointer: { lineStyle: { color: "rgba(255,255,255,0.25)" }, crossStyle: { color: "rgba(255,255,255,0.25)" } },
  },
  dataZoom: {
    backgroundColor: "transparent", borderColor: "rgba(255,255,255,0.06)", fillerColor: "rgba(91,140,255,0.12)",
    handleColor: "#5b8cff", dataBackgroundColor: "#2a2f3b", textStyle: { color: LABEL },
    dataBackground: { lineStyle: { color: "#3a4150" }, areaStyle: { color: "rgba(91,140,255,0.06)" } },
    selectedDataBackground: { lineStyle: { color: "#5b8cff" }, areaStyle: { color: "rgba(91,140,255,0.15)" } },
    moveHandleStyle: { color: "#2a2f3b" },
  },
});

export default function Chart({ option, height = 380, className, onEvents, notMerge = true }: {
  option: EChartsOption; height?: number | string; className?: string;
  onEvents?: Record<string, (p: unknown) => void>; notMerge?: boolean;
}) {
  return (
    <ReactEChartsCore
      echarts={echarts}
      option={{ animationDuration: 900, animationEasing: "cubicOut", ...option }}
      theme="pairs-dark"
      notMerge={notMerge}
      lazyUpdate
      onEvents={onEvents}
      style={{ height, width: "100%" }}
      className={className}
      opts={{ renderer: "canvas" }}
    />
  );
}
