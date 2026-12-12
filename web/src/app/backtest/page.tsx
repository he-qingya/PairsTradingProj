import type { Metadata } from "next";
import BacktestView from "./view";

export const metadata: Metadata = { title: "Backtest vs baselines" };
export default function Page() { return <BacktestView />; }
