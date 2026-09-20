"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { Search, SearchX, ShieldAlert } from "lucide-react";
import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import EmptyState from "../../components/EmptyState";
import Cmd from "../../components/Cmd";
import { INVITE_URL } from "../../lib/api";
import { useFavicon } from "../../lib/useFavicon";
import { useStats } from "../../lib/stats";
import { CATEGORY_ORDER, categoryMeta } from "../../lib/categories";
import { TOOLS } from "../../lib/tools";
import type { CatalogCommand } from "../../lib/types";

/** `initial` is fetched at build time, so this page is never empty on first paint. */
export default function CommandsClient({ initial }: { initial: CatalogCommand[] }) {
  const commands = initial;
  const { stats } = useStats();
  const params = useSearchParams();
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState<string | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  useFavicon(stats?.avatar_url);

  // ?q= lets the palette (and any shared link) land on a pre-filtered view.
  useEffect(() => {
    const q = params.get("q");
    if (q) setSearch(q);
  }, [params]);

  // "/" focuses search, the way it does in Discord itself. Escape clears.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = document.activeElement;
      const typing = el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement;
      if (e.key === "/" && !typing) {
        e.preventDefault();
        searchRef.current?.focus();
      } else if (e.key === "Escape" && el === searchRef.current) {
        setSearch("");
        searchRef.current?.blur();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const categories = useMemo(() => {
    const seen = new Set(commands.map((c) => c.category));
    return [...CATEGORY_ORDER.filter((c) => seen.has(c)), ...[...seen].filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [commands]);

  const counts = useMemo(() => {
    const map: Record<string, number> = {};
    for (const c of commands) map[c.category] = (map[c.category] ?? 0) + 1;
    return map;
  }, [commands]);

  const sections = useMemo(() => {
    const term = search.trim().toLowerCase();
    const byCategory: Record<string, CatalogCommand[]> = {};
    for (const cmd of commands) (byCategory[cmd.category] = byCategory[cmd.category] || []).push(cmd);
    const cats = activeCategory ? [activeCategory] : categories;
    return cats
      .map((category) => ({
        category,
        commands: (byCategory[category] || []).filter(
          (cmd) =>
            !term ||
            cmd.name.toLowerCase().includes(term) ||
            (cmd.description || "").toLowerCase().includes(term) ||
            (cmd.subcommands || []).join(" ").toLowerCase().includes(term)
        ),
      }))
      .filter((s) => s.commands.length > 0);
  }, [commands, search, activeCategory, categories]);

  const matchCount = sections.reduce((n, s) => n + s.commands.length, 0);
  const filtering = !!search.trim() || !!activeCategory;

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar active="commands" />

      <main id="main" className="flex-1">
        <div className="shell pb-6 pt-28 sm:pt-32">
          <div className="max-w-2xl">
            <p className="eyebrow mb-3">Reference</p>
            <h1 className="h-page">Commands</h1>
            <p className="lede mt-3">
              All {stats?.commands ?? commands.length} commands across five modules. Run{" "}
              <Cmd name="help" /> in Discord for the same list, live.
            </p>
          </div>
        </div>

        {/* Search and filters stay pinned: with 100+ commands you refine far
            more often than you scroll back up to the controls. */}
        <div className="sticky top-14 z-30 border-y border-line bg-surface/90 backdrop-blur-md">
          <div className="shell py-3">
            <div className="relative">
              <label htmlFor="command-search" className="sr-only">Search commands</label>
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3"
                aria-hidden="true"
              />
              <input
                ref={searchRef}
                id="command-search"
                type="search"
                placeholder="Search commands..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="field pl-9 pr-14"
              />
              {!search && (
                <kbd className="kbd pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 sm:block">
                  /
                </kbd>
              )}
            </div>

            {categories.length > 1 && (
              <div className="scroll-strip -mx-5 mt-2.5 gap-1.5 px-5 max-sm:mask-fade-x sm:mx-0 sm:flex-wrap sm:px-0 sm:[contain:none]">
                <button
                  onClick={() => setActiveCategory(null)}
                  aria-pressed={activeCategory === null}
                  className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg border px-3 text-[13px] font-medium transition-colors duration-fast ease-out ${
                    activeCategory === null
                      ? "border-brand/50 bg-brand-dim text-ink"
                      : "border-line text-ink-2 hover:bg-surface-1 hover:text-ink"
                  }`}
                >
                  All
                  <span className="tabular-nums text-ink-3">{commands.length}</span>
                </button>
                {categories.map((cat) => {
                  const meta = categoryMeta(cat);
                  const on = activeCategory === cat;
                  return (
                    <button
                      key={cat}
                      onClick={() => setActiveCategory(on ? null : cat)}
                      aria-pressed={on}
                      className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg border px-3 text-[13px] font-medium transition-colors duration-fast ease-out ${
                        on
                          ? "border-brand/50 bg-brand-dim text-ink"
                          : "border-line text-ink-2 hover:bg-surface-1 hover:text-ink"
                      }`}
                    >
                      <meta.icon className={`h-3.5 w-3.5 ${on ? "text-brand" : ""}`} strokeWidth={2} aria-hidden="true" />
                      {meta.label}
                      <span className="tabular-nums text-ink-3">{counts[cat] ?? 0}</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        <div className="shell py-8">
          {/* Result count is announced, so filtering is legible without sight. */}
          <p className="sr-only" role="status" aria-live="polite">
            {matchCount} commands shown
          </p>

          {sections.length === 0 && (
            <EmptyState
              icon={SearchX}
              title="No matches"
              message={search.trim() ? `Nothing matches "${search.trim()}".` : "No commands in this module."}
              action={
                filtering && (
                  <button
                    onClick={() => {
                      setSearch("");
                      setActiveCategory(null);
                    }}
                    className="btn-secondary btn-sm"
                  >
                    Clear filters
                  </button>
                )
              }
            />
          )}

          <div className="space-y-12">
            {sections.map(({ category, commands: cmds }) => {
              const meta = categoryMeta(category);
              return (
                <section key={category}>
                  <h2 className="rule-heading mb-4">
                    <meta.icon className="h-4 w-4 shrink-0 text-brand" strokeWidth={2} aria-hidden="true" />
                    {meta.label}
                    <span className="tabular-nums font-normal">{cmds.length}</span>
                  </h2>

                  <ul className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                    {cmds.map((cmd) => {
                      const tool = TOOLS.find((t) => t.cmd === cmd.name);
                      return (
                        <li key={cmd.name} className="card flex flex-col p-4">
                          <Link
                            prefetch={false}
                            href={`/commands/${cmd.name}`}
                            className="self-start rounded-sm"
                            aria-label={`About the ${cmd.name} command`}
                          >
                            <Cmd name={cmd.name} />
                          </Link>
                          <p className="mt-2.5 flex-1 text-[13px] leading-relaxed text-ink-2">
                            {cmd.description || "No description provided."}
                          </p>

                          {cmd.subcommands?.length > 0 && (
                            <ul className="mt-3 flex flex-wrap gap-1">
                              {cmd.subcommands.map((s) => (
                                <li
                                  key={s}
                                  className="rounded border border-line bg-surface-2 px-1.5 py-0.5 font-mono text-[11px] text-ink-2"
                                >
                                  {s}
                                </li>
                              ))}
                            </ul>
                          )}

                          <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 border-t border-line-soft pt-3">
                            {cmd.permissions?.length > 0 ? (
                              <span className="badge-warn">
                                <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                                {cmd.permissions.join(", ")}
                              </span>
                            ) : (
                              <span className="badge-neutral">Anyone</span>
                            )}
                            {tool && (
                              <Link prefetch={false}
                                href={tool.href}
                                className="ml-auto rounded-sm text-xs font-medium text-brand hover:underline"
                              >
                                Try in browser →
                              </Link>
                            )}
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </section>
              );
            })}
          </div>
        </div>

        <section className="rule">
          <div className="shell section-sm text-center">
            <h2 className="h-section">Start using Tether today</h2>
            <p className="lede mx-auto mt-3 max-w-md">
              Add the bot, then run <Cmd name="help" /> to explore everything from inside Discord.
            </p>
            <a href={INVITE_URL} className="btn-primary btn-lg mt-8">
              Add to Discord
            </a>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
