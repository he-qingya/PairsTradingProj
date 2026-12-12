"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import clsx from "clsx";
import { AnimatePresence, motion } from "motion/react";
import Logo from "./Logo";

export const NAV = [
  { href: "/", label: "Overview" },
  { href: "/universe", label: "Universe" },
  { href: "/pairs", label: "Pair explorer" },
  { href: "/backtest", label: "Backtest" },
  { href: "/model", label: "Final test" },
  { href: "/screener", label: "Screener" },
  { href: "/methodology", label: "Methodology" },
];

export const REPO = "https://github.com/ETF-Pair-Arbitrage-ML/PairsTradingProj";

export default function Nav() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  return (
    <div className="sticky top-0 z-50">
      <nav className="border-b border-line bg-ink/70 backdrop-blur-xl supports-[backdrop-filter]:bg-ink/55">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-6 px-6">
          <Link href="/" className="flex items-center gap-2.5" onClick={() => setOpen(false)}>
            <Logo />
            <div className="leading-tight">
              <div className="text-[15px] font-semibold tracking-tight">PairsLab</div>
              <div className="text-[10px] font-medium uppercase tracking-[0.16em] text-faint">ETF stat-arb research</div>
            </div>
          </Link>
          <div className="hidden items-center gap-1 lg:flex">
            {NAV.map((n) => (
              <Link key={n.href} href={n.href}
                className={clsx("relative rounded-lg px-3 py-2 text-sm transition-colors", active(n.href) ? "text-white" : "text-muted hover:text-fg")}>
                {active(n.href) && (
                  <motion.span layoutId="nav-pill" className="absolute inset-0 rounded-lg bg-white/[0.07]" transition={{ type: "spring", bounce: 0.2, duration: 0.5 }} />
                )}
                <span className="relative">{n.label}</span>
              </Link>
            ))}
          </div>
          <div className="hidden items-center gap-2 lg:flex">
            <a href={REPO} target="_blank" rel="noreferrer" className="rounded-lg px-3 py-2 text-sm text-muted transition hover:text-fg">GitHub</a>
            <Link href="/lab" className="group relative inline-flex items-center gap-1.5 rounded-lg bg-white px-3.5 py-2 text-sm font-medium text-black transition hover:bg-white/90">
              Open Pair lab
              <span className="transition-transform group-hover:translate-x-0.5">→</span>
            </Link>
          </div>
          <button className="rounded-lg p-2 text-muted lg:hidden" onClick={() => setOpen((o) => !o)} aria-label="Menu">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              {open ? <path d="M6 6l12 12M18 6 6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
        <div className="h-px w-full animate-flow bg-[linear-gradient(90deg,transparent,#5b8cff,#8b5cf6,#22d3ee,transparent)] bg-[length:300%_100%] opacity-40" />
      </nav>
      <AnimatePresence>
        {open && (
          <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }}
            className="border-b border-line bg-ink/95 px-6 py-4 backdrop-blur-xl lg:hidden">
            {[...NAV, { href: "/lab", label: "Pair lab" }, { href: "/news", label: "News tracker (demo)" }].map((n) => (
              <Link key={n.href} href={n.href} onClick={() => setOpen(false)}
                className={clsx("block rounded-lg px-3 py-2.5 text-sm", active(n.href) ? "bg-white/[0.06] text-white" : "text-muted")}>
                {n.label}
              </Link>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
