import Link from "next/link";
import Logo from "./Logo";
import { REPO } from "./Nav";

const COLS = [
  { title: "Research", links: [["Universe map", "/universe"], ["Correlation heatmap", "/universe#heatmap"], ["Pair explorer", "/pairs"], ["Methodology", "/methodology"]] },
  { title: "Results", links: [["Backtest vs baselines", "/backtest"], ["Final test and model", "/model"], ["Pair screener", "/screener"]] },
  { title: "Tools", links: [["Pair lab", "/lab"], ["What-if rules", "/backtest#what-if"], ["News tracker (demo)", "/news"], ["Engine API docs", `${(process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "")}/docs`]] },
];

export default function Footer() {
  return (
    <footer className="mt-24 border-t border-line">
      <div className="mx-auto grid max-w-7xl gap-10 px-6 py-14 md:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-2.5"><Logo /><span className="font-semibold">PairsLab</span></div>
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-muted">
            ML-assisted statistical arbitrage on US ETFs. NUS Fintech Society ML/AI capstone by Lincoln You,
            Muhammad Syahid and He Qingya.
          </p>
          <a href={REPO} target="_blank" rel="noreferrer" className="mt-4 inline-block text-sm text-accent hover:underline">Source code on GitHub →</a>
        </div>
        {COLS.map((c) => (
          <div key={c.title}>
            <div className="text-xs font-semibold uppercase tracking-[0.14em] text-faint">{c.title}</div>
            <ul className="mt-4 space-y-2.5">
              {c.links.map(([l, h]) => (
                <li key={h}>{h.startsWith("http") ? <a href={h} target="_blank" rel="noreferrer" className="text-sm text-muted transition hover:text-fg">{l}</a> : <Link href={h} className="text-sm text-muted transition hover:text-fg">{l}</Link>}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-6 py-6 text-xs text-faint md:flex-row md:justify-between">
          <span>Every number comes from saved files built on prices frozen at 4 Dec 2026. Nothing here is live, and none of it is investment advice.</span>
          <span>© 2026 NUS Fintech Society capstone team</span>
        </div>
      </div>
    </footer>
  );
}
