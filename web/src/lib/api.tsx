"use client";
/* The live Python engine (FastAPI, in api/). Pages that only show frozen results never need it. */
import { useEffect, useState } from "react";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`${API_URL}${path}`, body === undefined ? undefined : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((data && (data.detail as string)) || `Engine error ${r.status}`);
  return data as T;
}

export type EngineState = "waking" | "online" | "offline";

/** Pings the engine on page load. A free server may be asleep: the first ping wakes it (up to about a minute). */
export function useEngine(): EngineState {
  const [state, setState] = useState<EngineState>("waking");
  useEffect(() => {
    let live = true;
    const started = Date.now();
    const ping = async () => {
      try {
        const r = await fetch(`${API_URL}/health`, { cache: "no-store" });
        if (r.ok) { if (live) setState("online"); return; }
      } catch { /* still waking */ }
      if (!live) return;
      if (Date.now() - started > 90_000) setState("offline");
      else setTimeout(ping, 3000);
    };
    ping();
    return () => { live = false; };
  }, []);
  return state;
}

export function EngineBadge({ state }: { state: EngineState }) {
  const s = {
    online: ["bg-pos", "Live engine online"],
    waking: ["bg-warn animate-pulse", "Waking the live engine…"],
    offline: ["bg-neg", "Live engine offline"],
  }[state];
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-line bg-white/[0.03] px-3 py-1 text-xs text-muted">
      <span className={`h-1.5 w-1.5 rounded-full ${s[0]}`} />{s[1]}
    </span>
  );
}
