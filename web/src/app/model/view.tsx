"use client";
import { useMemo, useState } from "react";
import clsx from "clsx";
import type { EChartsOption } from "echarts";
import Chart from "@/components/Chart";
import { Callout, Card, PageHeader, Section, Segmented, Stat } from "@/components/ui";
import { STRATEGY_COLORS, STRATEGY_NAMES, STRATEGY_ORDER, type ScoreRow, type StrategyKey } from "@/lib/data";
import { num, pct, tone, usd } from "@/lib/format";
import final from "../../../public/data/final.json";
import scoreboardJson from "../../../public/data/scoreboard.json";

const board = scoreboardJson as ScoreRow[];
const val = board.find((r) => r.split === "val" && r.strategy === "ml_filtered" && r.cost_mult === 1)!;
const test = board.find((r) => r.split === "test" && r.strategy === "ml_filtered" && r.cost_mult === 1)!;
const rt = final.random_test, rv = final.random_val;

const FEATURES: Record<string, string> = {
  days_since_window_start: "Days since the trading window started",
  spread_std: "How wide the spread normally swings",
  corr_60d: "60-day correlation of the two ETFs",
  half_life: "Half-life of the gap",
  spy_return_20d: "S&P 500's last 20-day return",
  z_change_5d: "Change in z over the last 5 days",
  corr_stability_60d: "Stability of that correlation",
  z: "z-score at the signal",
  vix: "VIX (market fear gauge)",
  same_group: "Both ETFs in the same group",
};
const MODEL_NAMES: Record<string, string> = {
  "logistic_C0.1": "Logistic, C = 0.1", "logistic_C1.0": "Logistic, C = 1", "logistic_C10.0": "Logistic, C = 10",
  xgboost_depth2: "XGBoost, depth 2", xgboost_depth3: "XGBoost, depth 3",
};

function histogram(runs: number[], model: number, mean: number): EChartsOption {
  const lo = Math.min(...runs, model), hi = Math.max(...runs, model);
  const bins = 28, w = (hi - lo) / bins || 0.001;
  const counts = Array(bins).fill(0);
  runs.forEach((r) => counts[Math.min(bins - 1, Math.floor((r - lo) / w))]++);
  const centres = counts.map((_, i) => +((lo + (i + 0.5) * w) * 100).toFixed(3));
  return {
    grid: { left: 48, right: 24, top: 36, bottom: 44 },
    tooltip: { trigger: "axis", formatter: (p: unknown) => { const a = (p as { value: [number, number] }[])[0]; return `Return ≈ ${a.value[0].toFixed(2)}%<br/><b>${a.value[1]}</b> random runs`; } },
    xAxis: { type: "value", name: "Total return of one run (%)", nameLocation: "middle", nameGap: 28, nameTextStyle: { color: "#5b6170" }, axisLabel: { formatter: "{value}%" } },
    yAxis: { type: "value", name: "Runs", nameTextStyle: { color: "#5b6170" } },
    series: [{
      type: "bar", barWidth: "92%", data: centres.map((c, i) => [c, counts[i]]),
      itemStyle: { color: "rgba(139,145,160,0.35)", borderRadius: [3, 3, 0, 0] },
      markLine: {
        symbol: "none", silent: true,
        data: [
          { xAxis: +(model * 100).toFixed(3), lineStyle: { color: "#5b8cff", width: 3, type: "solid" }, label: { formatter: `Our model ${pct(model)}`, color: "#7aa2ff", fontWeight: "bold", position: "end" } },
          { xAxis: +(mean * 100).toFixed(3), lineStyle: { color: "#8b91a0", type: "dashed" }, label: { formatter: `Random avg ${pct(mean)}`, color: "#8b91a0", position: "insideStartTop", rotate: 0, offset: [40, -8] } },
        ],
      },
    }],
  };
}

export default function Model() {
  const [period, setPeriod] = useState<"test" | "val">("test");
  const [shapSet, setShapSet] = useState<"test" | "val">("test");
  const hist = useMemo(() => period === "test"
    ? histogram(final.random_runs_test, rt.model_test_return, rt.mean_return)
    : histogram(final.random_runs_val, rv.model_validation_return, rv.mean_return), [period]);

  const shap = useMemo<EChartsOption>(() => {
    const rows = [...(shapSet === "test" ? final.shap_test : final.shap_val)].sort((a, b) => a.mean_absolute_shap - b.mean_absolute_shap);
    return {
      grid: { left: 270, right: 40, top: 10, bottom: 36 },
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v) => Number(v).toFixed(3) },
      xAxis: { type: "value", name: "Mean |SHAP|", nameLocation: "middle", nameGap: 26, nameTextStyle: { color: "#5b6170" } },
      yAxis: { type: "category", data: rows.map((r) => FEATURES[r.feature] ?? r.feature), axisLabel: { color: "#c3c8d4", fontSize: 12 } },
      series: [{ type: "bar", data: rows.map((r) => +r.mean_absolute_shap.toFixed(4)), barWidth: 14,
        itemStyle: { borderRadius: [0, 4, 4, 0], color: { type: "linear", x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: "rgba(91,140,255,0.35)" }, { offset: 1, color: "#7aa2ff" }] } } }],
    };
  }, [shapSet]);

  const sweep = useMemo<EChartsOption>(() => {
    const models = [...new Set(final.threshold_sweep.map((r) => r.model))];
    const cols = ["#6b7280", "#8b91a0", "#a5adbb", "#b78cff", "#5b8cff"];
    return {
      grid: { left: 52, right: 20, top: 64, bottom: 44 },
      legend: { top: 0, left: 0, data: models.map((m) => MODEL_NAMES[m] ?? m) },
      tooltip: { trigger: "axis", valueFormatter: (v) => Number(v).toFixed(2) },
      xAxis: { type: "value", name: "Score threshold", nameLocation: "middle", nameGap: 28, nameTextStyle: { color: "#5b6170" }, min: 0.3, max: 0.7 },
      yAxis: { type: "value", name: "Validation Sharpe", nameTextStyle: { color: "#5b6170" } },
      series: models.map((m, i) => ({
        name: MODEL_NAMES[m] ?? m, type: "line" as const, symbolSize: 7,
        data: final.threshold_sweep.filter((r) => r.model === m).map((r) => [r.threshold, +r.sharpe.toFixed(3)]),
        lineStyle: { width: m === "xgboost_depth3" ? 2.6 : 1.4, color: cols[i] }, itemStyle: { color: cols[i] },
      })),
    };
  }, []);

  const t1 = STRATEGY_ORDER.map((s) => board.find((r) => r.split === "test" && r.cost_mult === 1 && r.strategy === s)!);
  const byYear = final.by_year.ml_filtered;
  const byGroup = final.by_group.ml_filtered;

  return (
    <>
      <PageHeader eyebrow="Results · Final test" title="Validation looked promising. The test did not."
        intro="The trade filter was chosen on 2021–2023, then frozen and run once on 2 Jan 2024 to 4 Dec 2026. This page shows whether it really helped, and what it was paying attention to." />

      <div className="mx-auto max-w-7xl px-6 pt-10">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Validation return (2021–23)" value={pct(val.total_return)} valueClass={tone(val.total_return)} sub={`${val.n_trades} trades · Sharpe ${num(val.sharpe)}`} />
          <Stat label="Final test return (2024–26)" value={pct(test.total_return)} valueClass={tone(test.total_return)} sub={`${test.n_trades} trades · Sharpe ${num(test.sharpe)}`} />
          <Stat label="Test ROC-AUC" value={num(final.classification.roc_auc, 3)} sub="0.5 = coin flip" />
          <Stat label="Random filters beating the model" value={pct(rt.share_beating_model_return, 1, false)} valueClass="text-warn" sub={`of ${rt.repetitions} runs on the test years`} />
        </div>
      </div>

      <Section title="Did the model beat picking trades at random?"
        desc={`We gave every signal a random score instead of the model's, kept about the same number of trades, and replayed the backtest ${rt.repetitions} times. A model with real skill should beat most random runs.`}
        right={<Segmented value={period} onChange={setPeriod} options={[{ value: "test", label: "Final test 2024–26" }, { value: "val", label: "Validation 2021–23" }]} />}>
        <div className="grid gap-4 lg:grid-cols-[1fr_300px]">
          <Card><Chart option={hist} height={360} /></Card>
          <div className="space-y-3">
            <Stat label="Our model" value={pct(period === "test" ? rt.model_test_return : rv.model_validation_return)} valueClass="text-accent" />
            <Stat label="Random filters, average" value={pct(period === "test" ? rt.mean_return : rv.mean_return)} />
            <Stat label="Share of random runs that beat it" value={pct(period === "test" ? rt.share_beating_model_return : rv.share_beating_model_return, 1, false)} sub={period === "test" ? "a skilled model would be near 0%" : "about a coin flip"} />
          </div>
        </div>
        <p className="mt-4 text-sm text-muted">
          Validation: model and random filters were roughly tied, so the gain came from trading less, not from picking better. Test: random
          filters did better on average. This is a diagnostic, not a formal significance test.
        </p>
      </Section>

      <Section title="Final test scoreboard" desc="Normal costs, $10,000 account. Our strategy is highlighted.">
        <div className="grid gap-3 md:grid-cols-5">
          {t1.map((r) => (
            <div key={r.strategy} className={clsx("card p-5", r.strategy === "ml_filtered" && "ring-1 ring-accent/40")}>
              <div className="flex items-center gap-2 text-sm text-muted"><span className="h-2 w-2 rounded-full" style={{ background: STRATEGY_COLORS[r.strategy as StrategyKey] }} />{STRATEGY_NAMES[r.strategy as StrategyKey]}</div>
              <div className={clsx("num mt-3 text-2xl font-semibold", tone(r.total_return))}>{pct(r.total_return)}</div>
              <div className="num mt-2 text-xs text-faint">Sharpe {num(r.sharpe)} · DD {pct(r.max_drawdown)} · {r.n_trades} trades</div>
            </div>
          ))}
        </div>
      </Section>

      <Section title="How we chose the model" desc="Five candidates were trained on 2012–2020 and judged on 2021–2023 by Sharpe after costs, not by accuracy. XGBoost depth 3 at a 0.30 threshold won, then everything was frozen.">
        <div className="grid gap-4 lg:grid-cols-[1.15fr_1fr]">
          <Card pad={false} className="overflow-x-auto">
            <table className="tbl">
              <thead><tr><th>Model</th><th className="r">ROC-AUC</th><th className="r">Brier</th><th className="r">Val. Sharpe</th><th className="r">Val. return</th><th className="r">Trades</th></tr></thead>
              <tbody>
                {final.model_comparison.map((m) => (
                  <tr key={m.model} className={m.model === "xgboost_depth3" ? "bg-accent/[0.06]" : ""}>
                    <td className="font-medium">{MODEL_NAMES[m.model] ?? m.model}{m.model === "xgboost_depth3" && <span className="ml-2 rounded bg-accent/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-accent">Chosen</span>}</td>
                    <td className="r num">{num(m.roc_auc, 3)}</td><td className="r num">{num(m.brier, 3)}</td>
                    <td className={clsx("r num", tone(m.validation_sharpe))}>{num(m.validation_sharpe)}</td>
                    <td className={clsx("r num", tone(m.validation_total_return))}>{pct(m.validation_total_return)}</td>
                    <td className="r num">{m.validation_trades}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <Card><Chart option={sweep} height={300} /></Card>
        </div>
      </Section>

      <Section title="What the model paid attention to (SHAP)"
        desc="SHAP splits each prediction into how much each input pushed it up or down. Longer bars mean the input mattered more to the model. That is not the same as causing convergence, and with a test ROC-AUC of 0.51 these patterns did not become a trading edge."
        right={<Segmented value={shapSet} onChange={setShapSet} options={[{ value: "test", label: "Test signals" }, { value: "val", label: "Validation signals" }]} />}>
        <Card><Chart option={shap} height={400} /></Card>
      </Section>

      <Section title="Where it won and lost" desc="Our strategy on the final test, split by calendar year and by ETF group.">
        <div className="grid gap-4 lg:grid-cols-2">
          <Card pad={false} className="overflow-x-auto">
            <table className="tbl">
              <thead><tr><th>Year</th><th className="r">Return</th><th className="r">Sharpe</th><th className="r">Max drawdown</th><th className="r">Trades</th></tr></thead>
              <tbody>{byYear.map((y) => (
                <tr key={y.year}><td className="num">{y.year}</td><td className={clsx("r num", tone(y.total_return))}>{pct(y.total_return)}</td><td className="r num">{num(y.sharpe)}</td><td className="r num text-neg/90">{pct(y.max_drawdown)}</td><td className="r num">{y.executed_trades}</td></tr>
              ))}</tbody>
            </table>
          </Card>
          <Card pad={false} className="overflow-x-auto">
            <table className="tbl">
              <thead><tr><th>ETF group</th><th className="r">Trades</th><th className="r">Net P&amp;L</th><th className="r">Win rate</th></tr></thead>
              <tbody>{byGroup.map((g) => (
                <tr key={g.group}><td className="capitalize">{g.group}</td><td className="r num">{g.executed_trades}</td><td className={clsx("r num", tone(g.net_pnl_usd))}>{usd(g.net_pnl_usd)}</td><td className="r num">{pct(g.win_rate, 0, false)}</td></tr>
              ))}</tbody>
            </table>
          </Card>
        </div>
      </Section>

      <Section title="Limitations we state openly">
        <div className="grid gap-3 md:grid-cols-2">
          {[
            ["One test period", "About three years and only 31 filtered trades: too few to prove or rule out a small edge."],
            ["Equal-dollar legs", "Not beta-weighted, so many hedges are imperfect. A deliberate simplification, listed as future work."],
            ["Survivorship bias", "100 ETFs that still trade today. Funds that closed are missing from the universe."],
            ["Costs are estimates", "Real fees, bid-ask spreads and borrow rates vary by fund and over time."],
            ["What the score means", "The label is the probability the spread converges before a stop or timeout, not the probability of profit."],
            ["Frozen prices", "Data ends 4 Dec 2026. Nothing on this site is live, and none of it is investment advice."],
          ].map(([t, d]) => (
            <Card key={t}><div className="font-medium">{t}</div><p className="mt-1.5 text-sm leading-relaxed text-muted">{d}</p></Card>
          ))}
        </div>
        <div className="mt-5"><Callout>We ran the test once, kept the result, and report it as it came out. The value of the project is the honest pipeline: a result that would have caught a real edge if there had been one.</Callout></div>
      </Section>
    </>
  );
}
