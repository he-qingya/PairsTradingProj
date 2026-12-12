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

export * from "./constants";
