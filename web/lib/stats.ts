"use client";

import { useEffect, useState } from "react";
import { API_BASE, API_FETCH_OPTIONS } from "./api";
import type { Stats } from "./types";

/*
 * One /stats request per page load, shared by every component that needs it -
 * the hero preview, the status bar, the commands header. Same module-level
 * pub/sub as lib/toast: these are separate route trees, so a provider would
 * have to be threaded through all of them.
 */

export type StatsState = { stats: Stats | null; failed: boolean };

let state: StatsState = { stats: null, failed: false };
let listeners: Array<(s: StatsState) => void> = [];
let started = false;

function set(next: StatsState) {
  state = next;
  listeners.forEach((fn) => fn(next));
}

function load() {
  if (started) return;
  started = true;
  fetch(`${API_BASE}/stats`, API_FETCH_OPTIONS)
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error())))
    .then((stats: Stats) => set({ stats, failed: false }))
    .catch(() => set({ stats: null, failed: true }));
}

export function useStats(): StatsState {
  const [local, setLocal] = useState<StatsState>(state);

  useEffect(() => {
    listeners.push(setLocal);
    setLocal(state);
    load();
    return () => {
      listeners = listeners.filter((fn) => fn !== setLocal);
    };
  }, []);

  return local;
}

/** Formats a member count that can run into the millions. */
export function formatCount(n: number | null | undefined): string {
  if (n == null) return "-";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
}
