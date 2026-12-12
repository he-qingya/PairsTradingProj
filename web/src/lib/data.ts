"use client";
/* Loaders for the frozen JSON in public/data (made by `python -m scripts.export_web_data`).
   Every file is fetched once per visit and kept in memory. */
import { useEffect, useState } from "react";

const cache = new Map<string, Promise<unknown>>();

export function loadJson<T>(path: string): Promise<T> {
  if (!cache.has(path)) {
    cache.set(path, fetch(`/data/${path}`).then((r) => {
      if (!r.ok) throw new Error(`${path}: ${r.status}`);
      return r.json();
    }).catch((e) => { cache.delete(path); throw e; }));
  }
  return cache.get(path) as Promise<T>;
}

/** React hook: the parsed file, or undefined while loading. null if the file does not exist. */
export function useJson<T>(path: string | null): T | undefined | null {
  const [state, setState] = useState<{ path: string | null; value: T | undefined | null }>({ path, value: undefined });
  useEffect(() => {
    if (!path) return;
    let live = true;
    loadJson<T>(path).then((v) => live && setState({ path, value: v })).catch(() => live && setState({ path, value: null }));
    return () => { live = false; };
  }, [path]);
  return state.path === path ? state.value : undefined;
}

export type StrategyKey = "ml_filtered" | "ml_nofilter" | "coint" | "distance" | "cash";
export type SplitKey = "train" | "val" | "test";

export const STRATEGY_ORDER: StrategyKey[] = ["ml_filtered", "ml_nofilter", "coint", "distance", "cash"];
export const STRATEGY_NAMES: Record<StrategyKey, string> = {
  ml_filtered: "ML pairs + trade filter",
  ml_nofilter: "ML pairs, no filter",
  coint: "Cointegration only",
  distance: "Distance (textbook)",
  cash: "Cash",
};
export const STRATEGY_SHORT: Record<StrategyKey, string> = {
  ml_filtered: "ML + filter", ml_nofilter: "ML, no filter", coint: "Cointegration", distance: "Distance", cash: "Cash",
};
export const STRATEGY_COLORS: Record<StrategyKey, string> = {
  ml_filtered: "#5b8cff",
  ml_nofilter: "#a5c0ff",
  coint: "#f59e5b",
  distance: "#b78cff",
  cash: "#6b7280",
};
export const SPLIT_NAMES: Record<SplitKey, string> = {
  train: "Train", val: "Validation", test: "Final test",
};
export const SPLIT_YEARS: Record<SplitKey, string> = {
  train: "2012 – 2020", val: "2021 – 2023", test: "2024 – Dec 2026",
};

export interface ScoreRow {
  strategy: StrategyKey; split: SplitKey; cost_mult: number;
  total_return: number; annual_return: number; sharpe: number; max_drawdown: number;
  n_trades: number; win_rate: number | null; avg_holding_days: number | null;
  t_newey_west: number | null; p_newey_west: number | null;
}
export interface EquityFile { dates: string[]; equity: number[]; window: string[] | null }
export interface Trade {
  window_id: string; etf1: string; etf2: string; direction: number; signal_date: string; signal_z: number;
  prob: number | null; entry_date: string; exit_signal_date: string; exit_date: string; exit_reason: string;
  exit_z: number; holding_days: number; gross_pnl: number; transaction_costs: number; borrow_costs: number; net_pnl: number;
}
export interface WindowInfo {
  window_id: string; split: SplitKey; formation_start: string; formation_end: string; trading_start: string; trading_end: string;
}
export interface Meta {
  config: {
    sizing: { starting_capital: number; n_slots: number; leg_notional: number };
    signals: { entry_z: number; exit_z: number; stop_z: number; max_hold_days: number };
    costs: { transaction_cost_rate: number; borrow_fee_annual: number };
    pair_screening: { coint_pvalue_max: number; half_life_min_days: number; half_life_max_days: number; min_mean_crossings: number; distance_top_n: number };
    label: { display_name: string };
  };
  first_day: string; last_day: string; n_days: number; n_etfs: number;
  universe: { ticker: string; group: string }[];
  windows: WindowInfo[];
  tests_summary: { window_id: string; method: string; n_candidates: number; n_coint_tests: number; n_selected: number; expected_false_passes_at_5pct: number | null; split: string }[];
}
export interface PairRow {
  method: "ml" | "coint" | "distance"; etf1: string; etf2: string; alpha: number; beta: number; spread_mean: number;
  spread_std: number; half_life: number; coint_pvalue: number; n_crossings: number; cluster_id: number | null; same_group: boolean;
}
