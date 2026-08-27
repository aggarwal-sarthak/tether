"use client";

import { useEffect, useState } from "react";

/*
 * Save feedback used to be a 12px "Saved." that appeared next to the button and
 * was trivially missed. Toasts put confirmation in one predictable place across
 * every config page.
 *
 * Module-level pub/sub rather than a context provider: each dashboard route is
 * its own tree, so a provider would have to be threaded through all of them.
 */

export type ToastKind = "ok" | "error";

export interface Toast {
  id: number;
  kind: ToastKind;
  text: string;
}

const DURATION = 4000;

let items: Toast[] = [];
let listeners: Array<(t: Toast[]) => void> = [];
let nextId = 1;

function emit() {
  const snapshot = items;
  listeners.forEach((fn) => fn(snapshot));
}

export function toast(text: string, kind: ToastKind = "ok") {
  const id = nextId++;
  items = [...items, { id, kind, text }];
  emit();
  setTimeout(() => dismissToast(id), DURATION);
  return id;
}

export function dismissToast(id: number) {
  const next = items.filter((t) => t.id !== id);
  if (next.length === items.length) return;
  items = next;
  emit();
}

export function useToasts(): Toast[] {
  const [state, setState] = useState<Toast[]>(items);
  useEffect(() => {
    listeners.push(setState);
    setState(items);
    return () => {
      listeners = listeners.filter((fn) => fn !== setState);
    };
  }, []);
  return state;
}
