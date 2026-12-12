"use client";
/* The home page's hero visual: a real pair's gap z-score drawn on as the page loads, with the
   entry and exit bands and the five trades our rules made on it. */
import { motion } from "motion/react";
import hero from "../../public/data/hero.json";
import meta from "../../public/data/meta.json";

const W = 640, H = 300, PAD = { l: 34, r: 16, t: 18, b: 26 };

export default function HeroChart() {
  const { entry_z, exit_z, stop_z } = meta.config.signals;
  const z = hero.z as number[];
  const n = z.length;
  const lo = -3.2, hi = 3.2;
  const x = (i: number) => PAD.l + (i / (n - 1)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + ((hi - Math.max(lo, Math.min(hi, v))) / (hi - lo)) * (H - PAD.t - PAD.b);
  const path = z.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const area = `${path} L${x(n - 1)},${y(0)} L${x(0)},${y(0)} Z`;
  const idx = (d: string) => hero.dates.indexOf(d);
  const months = hero.dates.map((d, i) => [d, i] as const).filter(([d], i, a) => i === 0 || d.slice(5, 7) !== a[i - 1][0].slice(5, 7));

  return (
    <div className="card relative overflow-hidden p-0">
      <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
        <div className="flex items-center gap-3">
          <span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-pos opacity-60" /><span className="relative inline-flex h-2 w-2 rounded-full bg-pos" /></span>
          <span className="whitespace-nowrap text-sm font-medium">{hero.etf1} / {hero.etf2}</span>
          <span className="hidden whitespace-nowrap text-xs text-faint sm:inline">Gap z-score · H1 2022</span>
        </div>
        <span className="whitespace-nowrap text-xs text-muted">{hero.trades.length} trades · all closed by convergence</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="block w-full">
        <defs>
          <linearGradient id="hz-area" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#5b8cff" stopOpacity="0.25" />
            <stop offset="1" stopColor="#5b8cff" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="hz-line" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#7aa2ff" />
            <stop offset="0.6" stopColor="#a78bfa" />
            <stop offset="1" stopColor="#67e8f9" />
          </linearGradient>
        </defs>
        {/* entry band */}
        <rect x={PAD.l} y={y(entry_z)} width={W - PAD.l - PAD.r} height={y(-entry_z) - y(entry_z)} fill="rgba(255,255,255,0.025)" />
        {[[stop_z, "#f87171", "stop"], [entry_z, "#34d399", "enter"], [exit_z, "#8b91a0", "exit"]].flatMap(([lv, c, lab]) =>
          [1, -1].map((s) => (
            <g key={`${lab}${s}`}>
              <line x1={PAD.l} x2={W - PAD.r} y1={y(s * (lv as number))} y2={y(s * (lv as number))} stroke={c as string} strokeOpacity={0.45} strokeDasharray="3 5" />
              <text x={PAD.l - 6} y={y(s * (lv as number)) + 3} textAnchor="end" className="num" fontSize="9" fill="#5b6170">{s > 0 ? "+" : "−"}{lv}</text>
            </g>
          )),
        )}
        <line x1={PAD.l} x2={W - PAD.r} y1={y(0)} y2={y(0)} stroke="rgba(255,255,255,0.12)" />
        {months.map(([d, i]) => (
          <text key={d} x={x(i)} y={H - 8} fontSize="10" fill="#5b6170">{["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][+d.slice(5, 7) - 1]}</text>
        ))}
        {hero.trades.map((t, k) => {
          const a = idx(t.signal), b = idx(t.exit_signal);
          if (a < 0 || b < 0) return null;
          return (
            <motion.rect key={k} x={x(a)} y={PAD.t} width={Math.max(2, x(b) - x(a))} height={H - PAD.t - PAD.b}
              fill={t.pnl >= 0 ? "rgba(52,211,153,0.08)" : "rgba(248,113,113,0.07)"}
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 + (a / n) * 2.2, duration: 0.4 }} />
          );
        })}
        <motion.path d={area} fill="url(#hz-area)" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 1.6, duration: 1 }} />
        <motion.path d={path} fill="none" stroke="url(#hz-line)" strokeWidth="2" strokeLinejoin="round"
          initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 2.6, ease: "easeInOut", delay: 0.2 }} />
        {hero.trades.map((t, k) => {
          const a = idx(t.signal), b = idx(t.exit_signal);
          if (a < 0 || b < 0) return null;
          return (
            <g key={k}>
              <motion.circle cx={x(a)} cy={y(z[a])} r="4" fill="#05060a" stroke="#34d399" strokeWidth="2"
                initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: 0.2 + (a / n) * 2.6, type: "spring" }} />
              <motion.circle cx={x(b)} cy={y(z[b])} r="4" fill="#05060a" stroke="#eceef3" strokeWidth="2"
                initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: 0.2 + (b / n) * 2.6, type: "spring" }} />
            </g>
          );
        })}
      </svg>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-line px-5 py-3 text-xs text-muted">
        <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full ring-2 ring-pos" />Enter when |z| &gt; {entry_z}</span>
        <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full ring-2 ring-fg" />Exit when |z| ≤ {exit_z}</span>
        <span className="flex items-center gap-1.5"><span className="h-px w-4 border-t border-dashed border-neg" />Stop at |z| ≥ {stop_z}</span>
      </div>
    </div>
  );
}
