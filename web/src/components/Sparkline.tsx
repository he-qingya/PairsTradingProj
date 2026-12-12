"use client";
import { motion } from "motion/react";
import { useJson, type EquityFile } from "@/lib/data";

export default function Sparkline({ file, color, height = 44 }: { file: string; color: string; height?: number }) {
  const eq = useJson<EquityFile>(file);
  if (!eq) return <div style={{ height }} />;
  const v = eq.equity;
  const step = Math.max(1, Math.floor(v.length / 160));
  const pts = v.filter((_, i) => i % step === 0 || i === v.length - 1);
  const lo = Math.min(...pts, 10000), hi = Math.max(...pts, 10000);
  const W = 200, H = height;
  const x = (i: number) => (i / (pts.length - 1)) * W;
  const y = (val: number) => (hi === lo ? H / 2 : 3 + ((hi - val) / (hi - lo)) * (H - 6));
  const d = pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p).toFixed(1)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" className="block w-full" style={{ height }}>
      <line x1="0" x2={W} y1={y(10000)} y2={y(10000)} stroke="rgba(255,255,255,0.12)" strokeDasharray="2 4" vectorEffect="non-scaling-stroke" />
      <motion.path d={d} fill="none" stroke={color} strokeWidth="1.6" vectorEffect="non-scaling-stroke"
        initial={{ pathLength: 0 }} whileInView={{ pathLength: 1 }} viewport={{ once: true }} transition={{ duration: 1.4, ease: "easeOut" }} />
    </svg>
  );
}
