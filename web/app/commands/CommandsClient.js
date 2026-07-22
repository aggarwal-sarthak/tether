"use client";

import { useEffect, useMemo, useState } from "react";
import { Settings, Shield, Wrench, Gamepad2, Info, Package } from "lucide-react";
import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import Reveal from "../../components/Reveal";
import { API_BASE, API_FETCH_OPTIONS, INVITE_URL } from "../../lib/api";

const CATEGORY_META = {
  admin: { icon: Settings, label: "Admin" },
  moderation: { icon: Shield, label: "Moderation" },
  utility: { icon: Wrench, label: "Utility" },
  valorant: { icon: Gamepad2, label: "Valorant" },
  information: { icon: Info, label: "Information" },
  system: { icon: Settings, label: "System" },
};
const CATEGORY_ORDER = ["admin", "moderation", "utility", "valorant", "information"];

function categoryMeta(cat) {
  return CATEGORY_META[cat] || { icon: Package, label: cat.charAt(0).toUpperCase() + cat.slice(1) };
}

export default function CommandsClient() {
  const [stats, setStats] = useState(null);
  const [commands, setCommands] = useState(null);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE}/stats`, API_FETCH_OPTIONS).then((r) => r.json()),
      fetch(`${API_BASE}/commands`, API_FETCH_OPTIONS).then((r) => r.json()),
    ])
      .then(([s, c]) => {
        setStats(s);
        setCommands(c);
      })
      .catch(() => setFailed(true));
  }, []);

  useEffect(() => {
    if (stats?.avatar_url) {
      const favicon = document.getElementById("dynamic-favicon");
      favicon?.setAttribute("type", "image/png");
      favicon?.setAttribute("href", stats.avatar_url);
    }
  }, [stats]);

  const categories = useMemo(() => {
    if (!commands) return [];
    const seen = new Set(commands.map((c) => c.category));
    return [...CATEGORY_ORDER.filter((c) => seen.has(c)), ...[...seen].filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [commands]);

  const sections = useMemo(() => {
    if (!commands) return [];
    const term = search.toLowerCase();
    const byCategory = {};
    for (const cmd of commands) {
      (byCategory[cmd.category] = byCategory[cmd.category] || []).push(cmd);
    }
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
      .filter((section) => section.commands.length > 0);
  }, [commands, search, activeCategory, categories]);

  return (
    <>
      <Navbar active="commands" avatarUrl={stats?.avatar_url} />

      <main>
      <section className="pt-32 pb-10 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          <p className="eyebrow">Reference</p>
          <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Commands</h1>
          <p className="text-lg text-zinc-400 max-w-xl">
            {stats?.commands != null ? `${stats.commands}+` : "-"} commands across 5 modules. Use{" "}
            <code className="text-brand">/help</code> in Discord for live descriptions.
          </p>
          <div className="mt-8 relative max-w-lg">
            <label htmlFor="command-search" className="sr-only">Search commands</label>
            <svg className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-600" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z" />
            </svg>
            <input
              id="command-search"
              type="text"
              placeholder="Search commands..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-zinc-600 transition-colors"
            />
          </div>

          {categories.length > 1 && (
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                onClick={() => setActiveCategory(null)}
                aria-pressed={activeCategory === null}
                className={`text-xs font-medium px-3 py-1.5 rounded-md border transition-colors ${
                  activeCategory === null
                    ? "bg-white text-black border-white"
                    : "border-zinc-800 text-zinc-400 hover:border-zinc-600 hover:text-white"
                }`}
              >
                All
              </button>
              {categories.map((cat) => {
                const meta = categoryMeta(cat);
                return (
                  <button
                    key={cat}
                    onClick={() => setActiveCategory(cat === activeCategory ? null : cat)}
                    aria-pressed={activeCategory === cat}
                    className={`inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-md border transition-colors ${
                      activeCategory === cat
                        ? "bg-white text-black border-white"
                        : "border-zinc-800 text-zinc-400 hover:border-zinc-600 hover:text-white"
                    }`}
                  >
                    <meta.icon className="w-3.5 h-3.5" strokeWidth={2} aria-hidden="true" />
                    {meta.label}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </section>

      <section className="py-8 px-4 sm:px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          {!commands && !failed && <div className="text-center text-zinc-400 py-20">Loading commands...</div>}
          {failed && <div className="text-center text-zinc-400 py-20">Failed to load commands.</div>}
          {commands && sections.length === 0 && (
            <div className="text-center text-zinc-400 py-20">No commands match &ldquo;{search}&rdquo;.</div>
          )}

          {sections.map(({ category, commands: cmds }, sIdx) => {
            const meta = categoryMeta(category);
            return (
              <Reveal className="mb-16" key={category} delay={sIdx * 40}>
                <div className="flex items-center gap-2 mb-5">
                  <meta.icon className="w-4 h-4 text-zinc-400" strokeWidth={2} aria-hidden="true" />
                  <span className="text-sm font-medium text-zinc-300">{meta.label}</span>
                  <div className="h-px flex-1 bg-zinc-900 ml-2" />
                </div>
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {cmds.map((cmd) => (
                    <div className="surface rounded-lg p-5" key={cmd.name}>
                      <h3 className="text-sm font-semibold text-white mb-1 font-mono">{cmd.name}</h3>
                      <p className="text-zinc-400 text-sm">{cmd.description || "No description provided."}</p>
                      {cmd.subcommands?.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-1">
                          {cmd.subcommands.map((s) => (
                            <code key={s} className="text-xs bg-zinc-900 text-zinc-400 px-2 py-0.5 rounded">
                              {s}
                            </code>
                          ))}
                        </div>
                      )}
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        {cmd.permissions?.length > 0 ? (
                          <span className="inline-block text-xs px-2 py-1 rounded text-amber-400 bg-amber-500/10 border border-amber-500/20">
                            Requires: {cmd.permissions.join(", ")}
                          </span>
                        ) : (
                          <span className="inline-block text-xs text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-1 rounded">
                            Public
                          </span>
                        )}
                        {cmd.name === "color" && (
                          <a href="/color" className="text-xs text-brand hover:underline">
                            Try it in-browser →
                          </a>
                        )}
                        {cmd.name === "calc" && (
                          <a href="/calc" className="text-xs text-brand hover:underline">
                            Try it in-browser →
                          </a>
                        )}
                        {cmd.name === "qr" && (
                          <a href="/qr" className="text-xs text-brand hover:underline">
                            Try it in-browser →
                          </a>
                        )}
                        {cmd.name === "define" && (
                          <a href="/define" className="text-xs text-brand hover:underline">
                            Try it in-browser →
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </Reveal>
            );
          })}
        </div>
      </section>

      <section className="py-24 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60 mt-8">
        <div className="max-w-xl mx-auto text-center">
          <h2 className="text-3xl md:text-4xl font-semibold text-white mb-4">Start using Tether today</h2>
          <p className="text-zinc-400 mb-8">Invite the bot and use <code className="text-brand">/help</code> to explore all commands.</p>
          <a href={INVITE_URL} className="btn-primary px-6 py-3 rounded-md font-medium inline-block">Add to Discord</a>
        </div>
      </section>
      </main>

      <Footer avatarUrl={stats?.avatar_url} />
    </>
  );
}
