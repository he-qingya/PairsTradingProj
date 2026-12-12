"use client";
import { loadJson } from "./data";

/** Closes for two tickers between two dates (inclusive), on days both have a price. */
export async function pairPrices(a: string, b: string, start: string, end: string) {
  const [dates, pa, pb] = await Promise.all([
    loadJson<string[]>("prices/dates.json"), loadJson<(number | null)[]>(`prices/${a}.json`), loadJson<(number | null)[]>(`prices/${b}.json`),
  ]);
  const out = { dates: [] as string[], p1: [] as number[], p2: [] as number[] };
  for (let i = 0; i < dates.length; i++) {
    const d = dates[i];
    if (d < start || d > end) continue;
    const x = pa[i], y = pb[i];
    if (x == null || y == null) continue;
    out.dates.push(d); out.p1.push(x); out.p2.push(y);
  }
  return out;
}

/** z = (ln P1 − alpha − beta·ln P2 − mean) / std, with the formation fit held fixed (common/spread.py). */
export function zscores(p1: number[], p2: number[], f: { alpha: number; beta: number; spread_mean: number; spread_std: number }) {
  return p1.map((x, i) => +((Math.log(x) - f.alpha - f.beta * Math.log(p2[i]) - f.spread_mean) / f.spread_std).toFixed(4));
}

export const rebase = (v: number[]) => v.map((x) => +((100 * x) / v[0]).toFixed(3));
