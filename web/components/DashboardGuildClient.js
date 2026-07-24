"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import Switch from "./Switch";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { getSession } from "../lib/session";
import { CATEGORY_ORDER, categoryMeta } from "../lib/categories";

function authHeaders(session, extra) {
  return { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}`, ...extra };
}

const CONFIGURABLE_COMMANDS = {
  log: "log",
  alias: "alias",
  prefix: "prefix",
  sticky: "sticky",
  autonick: "autonick",
  statusrole: "statusrole",
  slowmode: "slowmode",
};

export default function DashboardGuildClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [config, setConfig] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);
  const [activeCategory, setActiveCategory] = useState(null);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load this server's config."))))
      .then((data) => {
        setConfig(data);
        setActiveCategory((prev) => prev ?? CATEGORY_ORDER.find((c) => c in data.categories) ?? Object.keys(data.categories)[0]);
      })
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  const categoryList = useMemo(() => {
    if (!config) return [];
    const present = Object.keys(config.categories);
    return [...CATEGORY_ORDER.filter((c) => present.includes(c)), ...present.filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [config]);

  const activeCommands = useMemo(() => {
    if (!config || !activeCategory) return [];
    return config.commands.filter((c) => c.category === activeCategory);
  }, [config, activeCategory]);

  async function setCommandEnabled(name, enabled) {
    const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/config`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify({ command: name, enabled }),
    });
    if (!res.ok) throw new Error();
    setConfig((prev) => ({
      ...prev,
      commands: prev.commands.map((c) => (c.name === name ? { ...c, enabled } : c)),
    }));
  }

  async function setCategoryEnabled(category, enabled) {
    setPending(category);
    try {
      const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/config`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ category, enabled }),
      });
      if (!res.ok) throw new Error();
      setConfig((prev) => ({ ...prev, categories: { ...prev.categories, [category]: enabled } }));
    } catch {
      setError(`Couldn't update this module. Try again.`);
    } finally {
      setPending(null);
    }
  }

  async function toggleCommand(cmd) {
    setPending(cmd.name);
    try {
      await setCommandEnabled(cmd.name, !cmd.enabled);
    } catch {
      setError(`Couldn't update ${cmd.name}. Try again.`);
    } finally {
      setPending(null);
    }
  }

  const activeMeta = activeCategory ? categoryMeta(activeCategory) : null;
  const activeEnabled = activeCategory ? config?.categories[activeCategory] : true;

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-5xl mx-auto">
            <p className="eyebrow">Dashboard</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">
              {config?.guild?.name || "Server config"}
            </h1>
            <p className="text-zinc-400 mb-10">Turn whole modules off, or fine-tune individual commands.</p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !config && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {config && (
              <div className="grid md:grid-cols-[200px_1fr] gap-8">
                <nav className="flex md:flex-col gap-1 overflow-x-auto md:overflow-visible pb-2 md:pb-0 min-w-0">
                  {categoryList.map((cat) => {
                    const meta = categoryMeta(cat);
                    const enabled = config.categories[cat];
                    const isActive = cat === activeCategory;
                    return (
                      <button
                        key={cat}
                        onClick={() => setActiveCategory(cat)}
                        className={`shrink-0 flex items-center gap-2 px-3 py-2 rounded-md text-sm text-left transition-colors ${
                          isActive ? "bg-zinc-900 text-white" : "text-zinc-400 hover:text-white hover:bg-zinc-900/60"
                        }`}
                      >
                        <meta.icon className="w-4 h-4 shrink-0" strokeWidth={2} aria-hidden="true" />
                        <span className="whitespace-nowrap">{meta.label}</span>
                        <span
                          className={`ml-auto w-1.5 h-1.5 rounded-full shrink-0 ${enabled ? "bg-emerald-500" : "bg-zinc-600"}`}
                          aria-hidden="true"
                        />
                      </button>
                    );
                  })}
                </nav>

                <div className="min-w-0">
                  {activeMeta && (
                    <div className="surface rounded-xl p-5 flex items-center justify-between gap-4 mb-6">
                      <div className="flex items-center gap-3 min-w-0">
                        <activeMeta.icon className="w-5 h-5 text-zinc-400 shrink-0" strokeWidth={2} aria-hidden="true" />
                        <div className="min-w-0">
                          <p className="text-sm font-semibold text-white">{activeMeta.label} module</p>
                          <p className="text-xs text-zinc-400">
                            {activeEnabled ? "Enabled - commands below can be toggled individually." : "Disabled - every command below is off."}
                          </p>
                        </div>
                      </div>
                      <Switch
                        checked={!!activeEnabled}
                        disabled={pending === activeCategory}
                        onChange={(v) => setCategoryEnabled(activeCategory, v)}
                        label={`Toggle ${activeMeta.label} module`}
                      />
                    </div>
                  )}

                  <div className="space-y-2">
                    {activeCommands.map((cmd) => (
                      <div key={cmd.name} className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4">
                        <div className="min-w-0">
                          <code className="text-sm text-white font-mono">{cmd.name}</code>
                          <p className="text-xs text-zinc-400 truncate">{cmd.description}</p>
                        </div>
                        <div className="flex items-center gap-3 shrink-0">
                          {CONFIGURABLE_COMMANDS[cmd.name] && (
                            <a
                              href={`/dashboard/guild/${CONFIGURABLE_COMMANDS[cmd.name]}?id=${guildId}`}
                              className="text-xs text-brand hover:underline"
                            >
                              Configure &rarr;
                            </a>
                          )}
                          <Switch
                            checked={cmd.enabled && !!activeEnabled}
                            disabled={!activeEnabled || pending === cmd.name}
                            onChange={() => toggleCommand(cmd)}
                            label={`Toggle ${cmd.name}`}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
