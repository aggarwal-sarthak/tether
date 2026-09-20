"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { ArrowRight } from "lucide-react";
import Cmd from "./Cmd";
import { MODULES } from "../lib/modules";

/**
 * Replaces five stacked marketing rows (roughly five screens of scrolling to
 * read twenty commands) with one panel the reader drives. Everything stays on
 * screen, and choosing a module is faster than scrolling past four others.
 *
 * Implemented as a real ARIA tablist, so arrow keys work the way a keyboard
 * user expects rather than requiring five separate tab stops.
 */
export default function ModuleExplorer() {
  const [active, setActive] = useState(0);
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const mod = MODULES[active];

  function onKeyDown(e: React.KeyboardEvent) {
    const delta = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
    if (!delta) return;
    e.preventDefault();
    const next = (active + delta + MODULES.length) % MODULES.length;
    setActive(next);
    tabRefs.current[next]?.focus();
  }

  return (
    <div className="grid gap-4 md:grid-cols-[15rem_1fr] md:gap-6">
      {/* Module picker: vertical rail on desktop, horizontal strip on mobile. */}
      <div
        role="tablist"
        aria-label="Modules"
        aria-orientation="vertical"
        onKeyDown={onKeyDown}
        className="scroll-strip -mx-5 gap-2 px-5 pb-1 max-md:mask-fade-x md:mx-0 md:flex-col md:gap-1 md:overflow-visible md:px-0 md:[contain:none]"
      >
        {MODULES.map((m, i) => {
          const isActive = i === active;
          return (
            <button
              key={m.key}
              ref={(el) => {
                tabRefs.current[i] = el;
              }}
              role="tab"
              id={`mod-tab-${m.key}`}
              aria-selected={isActive}
              aria-controls={`mod-panel-${m.key}`}
              tabIndex={isActive ? 0 : -1}
              onClick={() => setActive(i)}
              className={`group flex shrink-0 items-center gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm transition-colors duration-fast ease-out md:w-full ${
                isActive
                  ? "border-line-strong bg-surface-2 text-ink"
                  : "border-line text-ink-2 hover:bg-surface-1 hover:text-ink md:border-transparent"
              }`}
            >
              <m.icon
                className={`h-4 w-4 shrink-0 ${isActive ? "text-brand" : "text-ink-3 group-hover:text-ink-2"}`}
                strokeWidth={2}
                aria-hidden="true"
              />
              <span className="whitespace-nowrap font-medium md:whitespace-normal">{m.label}</span>
              <span className="ml-auto hidden text-xs tabular-nums text-ink-3 md:inline">{m.commands.length}</span>
            </button>
          );
        })}
      </div>

      <div
        role="tabpanel"
        id={`mod-panel-${mod.key}`}
        aria-labelledby={`mod-tab-${mod.key}`}
        // key= restarts the entry animation on change, so switching modules
        // reads as new content arriving rather than text silently swapping.
        key={mod.key}
        className="card animate-fade-up overflow-hidden"
      >
        <div className="border-b border-line p-5">
          <h3 className="font-display text-xl font-bold text-ink">{mod.tagline}</h3>
          <p className="mt-2 max-w-lg text-sm leading-relaxed text-ink-2">{mod.blurb}</p>
        </div>

        <ul className="divide-y divide-line-soft">
          {mod.commands.map((c) => (
            <li key={c.name} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 px-5 py-3">
              <Cmd name={c.name} />
              <span className="min-w-0 flex-1 text-[13px] text-ink-2">{c.desc}</span>
            </li>
          ))}
        </ul>

        <div className="border-t border-line p-4">
          <Link prefetch={false}
            href="/commands"
            className="group inline-flex items-center gap-1.5 text-sm font-medium text-brand hover:underline"
          >
            See every {mod.label.toLowerCase()} command
            <ArrowRight
              className="h-3.5 w-3.5 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
              aria-hidden="true"
            />
          </Link>
        </div>
      </div>
    </div>
  );
}
