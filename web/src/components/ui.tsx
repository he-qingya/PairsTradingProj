"use client";
import clsx from "clsx";
import { motion, useInView, animate } from "motion/react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

/** Fades and lifts its children in when they scroll into view (skipped for reduced-motion users by CSS). */
export function Reveal({ children, delay = 0, className, y = 16 }: { children: ReactNode; delay?: number; className?: string; y?: number }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.6, delay, ease: [0.21, 0.47, 0.32, 0.98] }}
    >
      {children}
    </motion.div>
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx("inline-flex items-center gap-2 rounded-full border border-line bg-white/[0.03] px-3 py-1 text-xs font-medium text-muted", className)}>
      {children}
    </div>
  );
}

export function PageHeader({ eyebrow, title, intro, children }: { eyebrow: string; title: ReactNode; intro: ReactNode; children?: ReactNode }) {
  return (
    <header className="relative overflow-hidden border-b border-line">
      <div className="pointer-events-none absolute inset-0 glow-top" />
      <div className="pointer-events-none absolute inset-0 bg-grid opacity-60" />
      <div className="relative mx-auto max-w-7xl px-6 pb-12 pt-16 md:pt-20">
        <Reveal>
          <div className="text-xs font-semibold uppercase tracking-[0.18em] text-accent">{eyebrow}</div>
          <h1 className="mt-4 max-w-4xl text-4xl font-semibold tracking-tight text-gradient md:text-5xl">{title}</h1>
          <p className="mt-5 max-w-3xl text-base leading-relaxed text-muted md:text-lg">{intro}</p>
          {children}
        </Reveal>
      </div>
    </header>
  );
}

export function Section({ title, kicker, desc, children, className, right }: {
  title: ReactNode; kicker?: string; desc?: ReactNode; children: ReactNode; className?: string; right?: ReactNode;
}) {
  return (
    <section className={clsx("mx-auto max-w-7xl px-6 py-12", className)}>
      <Reveal>
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            {kicker && <div className="mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-faint">{kicker}</div>}
            <h2 className="text-2xl font-semibold tracking-tight md:text-[28px]">{title}</h2>
            {desc && <p className="mt-2 max-w-3xl text-[15px] leading-relaxed text-muted">{desc}</p>}
          </div>
          {right}
        </div>
      </Reveal>
      <Reveal delay={0.05}>{children}</Reveal>
    </section>
  );
}

export function Card({ children, className, pad = true }: { children: ReactNode; className?: string; pad?: boolean }) {
  return <div className={clsx("card", pad && "p-5 md:p-6", className)}>{children}</div>;
}

export function Segmented<T extends string | number>({ options, value, onChange, size = "md" }: {
  options: { value: T; label: ReactNode }[]; value: T; onChange: (v: T) => void; size?: "sm" | "md";
}) {
  const id = useId();
  return (
    <div className="inline-flex rounded-xl border border-line bg-white/[0.02] p-1">
      {options.map((o) => {
        const active = o.value === value;
        return (
          <button
            key={String(o.value)}
            onClick={() => onChange(o.value)}
            className={clsx(
              "relative rounded-lg font-medium transition-colors",
              size === "sm" ? "px-2.5 py-1 text-xs" : "px-3.5 py-1.5 text-sm",
              active ? "text-white" : "text-muted hover:text-fg",
            )}
          >
            {active && (
              <motion.span layoutId={`seg-${id}`} className="absolute inset-0 rounded-lg bg-white/[0.09] ring-1 ring-white/10" transition={{ type: "spring", bounce: 0.15, duration: 0.4 }} />
            )}
            <span className="relative">{o.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export function Label({ children }: { children: ReactNode }) {
  return <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-faint">{children}</div>;
}

export function Stat({ label, value, sub, className, valueClass }: { label: ReactNode; value: ReactNode; sub?: ReactNode; className?: string; valueClass?: string }) {
  return (
    <div className={clsx("card p-5", className)}>
      <div className="text-xs font-medium text-muted">{label}</div>
      <div className={clsx("num mt-2 text-2xl font-semibold tracking-tight md:text-[28px]", valueClass)}>{value}</div>
      {sub && <div className="mt-1 text-xs text-faint">{sub}</div>}
    </div>
  );
}

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "pos" | "neg" | "accent" | "warn" }) {
  const t = {
    neutral: "bg-white/[0.06] text-muted ring-white/10",
    pos: "bg-pos/10 text-pos ring-pos/20",
    neg: "bg-neg/10 text-neg ring-neg/20",
    accent: "bg-accent/10 text-accent ring-accent/25",
    warn: "bg-warn/10 text-warn ring-warn/20",
  }[tone];
  return <span className={clsx("inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset", t)}>{children}</span>;
}

export function Skeleton({ h = 320, className }: { h?: number; className?: string }) {
  return <div className={clsx("animate-pulse rounded-xl bg-white/[0.03]", className)} style={{ height: h }} />;
}

export function Callout({ children, tone = "accent", title }: { children: ReactNode; tone?: "accent" | "warn" | "neg"; title?: ReactNode }) {
  const t = { accent: "border-accent/30 bg-accent/[0.06]", warn: "border-warn/30 bg-warn/[0.05]", neg: "border-neg/30 bg-neg/[0.05]" }[tone];
  const d = { accent: "bg-accent", warn: "bg-warn", neg: "bg-neg" }[tone];
  return (
    <div className={clsx("relative rounded-2xl border p-5 pl-6 text-[15px] leading-relaxed", t)}>
      <span className={clsx("absolute left-0 top-5 bottom-5 w-[3px] rounded-full", d)} />
      {title && <div className="mb-1 font-semibold text-fg">{title}</div>}
      <div className="text-[#c9cdd6]">{children}</div>
    </div>
  );
}

/** Counts up to `to` once visible. */
export function CountUp({ to, decimals = 0, prefix = "", suffix = "", className }: { to: number; decimals?: number; prefix?: string; suffix?: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const [v, setV] = useState(0);
  useEffect(() => {
    if (!inView) return;
    const c = animate(0, to, { duration: 1.4, ease: [0.16, 1, 0.3, 1], onUpdate: setV });
    return () => c.stop();
  }, [inView, to]);
  return <span ref={ref} className={className}>{prefix}{v.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}{suffix}</span>;
}

export function Select<T extends string>({ value, onChange, options, className }: {
  value: T; onChange: (v: T) => void; options: { value: T; label: string }[]; className?: string;
}) {
  return (
    <div className={clsx("relative", className)}>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value as T)}
        className="w-full appearance-none rounded-xl border border-line bg-panel-2 px-3.5 py-2.5 pr-9 text-sm text-fg outline-none transition focus:border-accent/60 focus:ring-2 focus:ring-accent/20"
      >
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      <svg className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" viewBox="0 0 20 20" fill="currentColor"><path d="M5.5 7.5 10 12l4.5-4.5" stroke="currentColor" strokeWidth="1.6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
    </div>
  );
}
