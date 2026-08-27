"use client";

import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Search, CornerDownLeft, ArrowUp, ArrowDown } from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface PaletteItem {
  id: string;
  label: string;
  /** Secondary line — what this is, or where it goes. */
  hint?: string;
  group: string;
  icon: LucideIcon;
  href: string;
  /** Extra text matched against the query but never displayed. */
  keywords?: string;
  /** Rendered at the row's trailing edge (e.g. a status pill). */
  trailing?: ReactNode;
}

interface CommandPaletteProps {
  items: PaletteItem[];
  open: boolean;
  onClose: () => void;
  placeholder?: string;
}

/**
 * Subsequence match — "sty" finds "Sticky messages" — with a score that favours
 * tighter, earlier matches. Good enough for a few hundred local items and
 * avoids pulling in a fuzzy-search dependency for one screen.
 */
function score(query: string, text: string): number {
  if (!query) return 0;
  const q = query.toLowerCase();
  const t = text.toLowerCase();

  const exact = t.indexOf(q);
  if (exact === 0) return 1000;
  if (exact > 0) return 800 - exact;

  let qi = 0;
  let first = -1;
  let last = -1;
  for (let i = 0; i < t.length && qi < q.length; i++) {
    if (t[i] === q[qi]) {
      if (first < 0) first = i;
      last = i;
      qi++;
    }
  }
  if (qi < q.length) return -1;
  // Reward compact spans near the start.
  return 400 - (last - first) - first;
}

export default function CommandPalette({ items, open, onClose, placeholder = "Search…" }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const results = useMemo(() => {
    if (!query.trim()) return items;
    return items
      .map((item) => ({ item, s: Math.max(score(query.trim(), item.label), score(query.trim(), item.keywords ?? "") - 200) }))
      .filter((r) => r.s > -1)
      .sort((a, b) => b.s - a.s)
      .map((r) => r.item);
  }, [items, query]);

  /*
   * Bucket into stable groups whose order comes from `items`, not from the
   * score. Grouping consecutive runs of a sorted list instead would let one
   * group name produce several sections ("This server / Servers / This
   * server") — visually confusing, and duplicate section keys corrupt React's
   * reconciliation, leaving stale rows on screen.
   */
  const groups = useMemo(() => {
    const order: string[] = [];
    for (const item of items) if (!order.includes(item.group)) order.push(item.group);

    const buckets = new Map<string, PaletteItem[]>();
    for (const item of results) {
      const bucket = buckets.get(item.group);
      if (bucket) bucket.push(item);
      else buckets.set(item.group, [item]);
    }
    return order
      .filter((name) => buckets.has(name))
      .map((name) => ({ name, items: buckets.get(name)! }));
  }, [items, results]);

  // Arrow keys walk the rendered order, so the highlight never jumps around.
  const flatOrder = useMemo(() => groups.flatMap((g) => g.items), [groups]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setIndex(0);
      // Focus after paint so the dialog is in the tree first.
      requestAnimationFrame(() => inputRef.current?.focus());
      document.body.style.overflow = "hidden";
      return () => {
        document.body.style.overflow = "";
      };
    }
  }, [open]);

  useEffect(() => setIndex(0), [query]);

  // Keep the highlighted row in view during keyboard navigation.
  useEffect(() => {
    if (!open) return;
    listRef.current?.querySelector('[data-active="true"]')?.scrollIntoView({ block: "nearest" });
  }, [index, open]);

  if (!open) return null;

  const go = (item: PaletteItem | undefined) => {
    if (!item) return;
    onClose();
    // assign() rather than `location.href =` — a full navigation, and not an
    // assignment to a property the type system treats as read-only.
    window.location.assign(item.href);
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown" || (e.key === "n" && e.ctrlKey)) {
      e.preventDefault();
      setIndex((i) => (flatOrder.length ? (i + 1) % flatOrder.length : 0));
    } else if (e.key === "ArrowUp" || (e.key === "p" && e.ctrlKey)) {
      e.preventDefault();
      setIndex((i) => (flatOrder.length ? (i - 1 + flatOrder.length) % flatOrder.length : 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      go(flatOrder[index]);
    } else if (e.key === "Escape") {
      e.preventDefault();
      onClose();
    }
  };

  // Where each group starts in flatOrder, so a row can derive its own index
  // instead of relying on a counter mutated during render.
  const groupOffsets: number[] = [];
  groups.reduce((n, g) => {
    groupOffsets.push(n);
    return n + g.items.length;
  }, 0);

  return (
    <div className="fixed inset-0 z-[90] flex items-start justify-center p-4 pt-[10vh] sm:pt-[14vh]">
      <div className="fixed inset-0 bg-black/70" onClick={onClose} aria-hidden="true" />

      <div
        role="dialog"
        aria-modal="true"
        aria-label="Search Tether"
        className="relative flex max-h-[70vh] w-full max-w-xl flex-col overflow-hidden rounded-xl border border-line-strong bg-surface-1 shadow-pop animate-toast-in"
        onKeyDown={onKeyDown}
      >
        <div className="flex shrink-0 items-center gap-3 border-b border-line px-4">
          <Search className="h-4 w-4 shrink-0 text-ink-3" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={placeholder}
            aria-label="Search"
            aria-autocomplete="list"
            aria-controls="palette-results"
            aria-activedescendant={flatOrder[index] ? `palette-${flatOrder[index].id}` : undefined}
            className="h-12 w-full bg-transparent text-[15px] text-ink outline-none placeholder:text-ink-3"
          />
          <kbd className="kbd shrink-0">Esc</kbd>
        </div>

        <div ref={listRef} id="palette-results" role="listbox" aria-label="Results" className="min-h-0 flex-1 overflow-y-auto p-2">
          {flatOrder.length === 0 ? (
            <p className="px-3 py-8 text-center text-sm text-ink-3">
              Nothing matches &ldquo;{query.trim()}&rdquo;.
            </p>
          ) : (
            groups.map((group, gi) => (
              <div key={`${group.name}-${gi}`} className="mb-1 last:mb-0">
                <p className="px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">
                  {group.name}
                </p>
                {group.items.map((item, ii) => {
                  const myIndex = groupOffsets[gi] + ii;
                  const isActive = myIndex === index;
                  return (
                    <a
                      key={item.id}
                      id={`palette-${item.id}`}
                      role="option"
                      aria-selected={isActive}
                      data-active={isActive}
                      href={item.href}
                      onMouseMove={() => setIndex(myIndex)}
                      onClick={(e) => {
                        e.preventDefault();
                        go(item);
                      }}
                      className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors duration-fast ${
                        isActive ? "bg-surface-3 text-ink" : "text-ink-2"
                      }`}
                    >
                      <item.icon
                        className={`h-4 w-4 shrink-0 ${isActive ? "text-brand" : "text-ink-3"}`}
                        strokeWidth={2}
                        aria-hidden="true"
                      />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-medium text-ink">{item.label}</span>
                        {item.hint && <span className="block truncate text-xs text-ink-3">{item.hint}</span>}
                      </span>
                      {item.trailing}
                      {isActive && (
                        <CornerDownLeft className="h-3.5 w-3.5 shrink-0 text-ink-3" aria-hidden="true" />
                      )}
                    </a>
                  );
                })}
              </div>
            ))
          )}
        </div>

        <div className="hidden shrink-0 items-center gap-4 border-t border-line px-4 py-2 text-[11px] text-ink-3 sm:flex">
          <span className="flex items-center gap-1.5">
            <ArrowUp className="h-3 w-3" aria-hidden="true" />
            <ArrowDown className="h-3 w-3" aria-hidden="true" />
            Navigate
          </span>
          <span className="flex items-center gap-1.5">
            <CornerDownLeft className="h-3 w-3" aria-hidden="true" />
            Open
          </span>
          <span className="ml-auto tabular-nums">{flatOrder.length} result{flatOrder.length === 1 ? "" : "s"}</span>
        </div>
      </div>
    </div>
  );
}
