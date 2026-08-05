"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import Switch from "./Switch";
import { useGuildConfig } from "../lib/useGuildConfig";
import { CATEGORY_ORDER, categoryMeta } from "../lib/categories";
import type { GuildConfigResponse, CommandEntry } from "../lib/types";

const CONFIGURABLE_COMMANDS: Record<string, string> = {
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
  const { session, data: config, setData: setConfig, error, setError, postConfig } = useGuildConfig<GuildConfigResponse>(
    guildId,
    "config",
    "Failed to load this server's config."
  );
  const [pending, setPending] = useState<string | null>(null);
  const [failedId, setFailedId] = useState<string | null>(null);
  const [activeCategory, setActiveCategory] = useState<string | null>(null);

  useEffect(() => {
    if (config) setActiveCategory((prev) => prev ?? CATEGORY_ORDER.find((c) => c in config.categories) ?? Object.keys(config.categories)[0]);
  }, [config]);

  const categoryList = useMemo(() => {
    if (!config) return [];
    const present = Object.keys(config.categories);
    return [...CATEGORY_ORDER.filter((c) => present.includes(c)), ...present.filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [config]);

  const activeCommands = useMemo(() => {
    if (!config || !activeCategory) return [];
    return config.commands.filter((c) => c.category === activeCategory);
  }, [config, activeCategory]);

  async function setCommandEnabled(name: string, enabled: boolean) {
    await postConfig({ command: name, enabled });
    setConfig((prev) =>
      prev
        ? { ...prev, commands: prev.commands.map((c) => (c.name === name ? { ...c, enabled } : c)) }
        : prev
    );
  }

  async function setCategoryEnabled(category: string, enabled: boolean) {
    setPending(category);
    setFailedId(null);
    try {
      await postConfig({ category, enabled });
      setConfig((prev) => (prev ? { ...prev, categories: { ...prev.categories, [category]: enabled } } : prev));
    } catch {
      setError(`Couldn't update this module. Try again.`);
      setFailedId(category);
    } finally {
      setPending(null);
    }
  }

  async function toggleCommand(cmd: CommandEntry) {
    setPending(cmd.name);
    setFailedId(null);
    try {
      await setCommandEnabled(cmd.name, !cmd.enabled);
    } catch {
      setError(`Couldn't update ${cmd.name}. Try again.`);
      setFailedId(cmd.name);
    } finally {
      setPending(null);
    }
  }

  const activeMeta = activeCategory ? categoryMeta(activeCategory) : null;
  const activeEnabled = activeCategory ? config?.categories[activeCategory] : true;

  return (
    <>
      <Navbar active="dashboard" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-5xl mx-auto">
            <p className="eyebrow">Dashboard</p>
            <h1 className="h1-page">
              {config?.guild?.name || "Server config"}
            </h1>
            <p className="text-zinc-400 mb-10">Turn whole modules off, or fine-tune individual commands.</p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {session?.token && !guildId && (
              <p className="text-sm text-red-400 mb-6">
                No server selected. <a href="/dashboard" className="text-brand hover:underline">Choose a server</a>.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && guildId && !config && !error && (
              <div className="grid md:grid-cols-[200px_1fr] gap-8" aria-label="Loading">
                <div className="space-y-1">
                  <div className="skeleton h-9 rounded-md" />
                  <div className="skeleton h-9 rounded-md" />
                  <div className="skeleton h-9 rounded-md" />
                </div>
                <div className="space-y-2">
                  <div className="skeleton h-16 rounded-xl mb-4" />
                  <div className="skeleton h-12 rounded-lg" />
                  <div className="skeleton h-12 rounded-lg" />
                  <div className="skeleton h-12 rounded-lg" />
                </div>
              </div>
            )}

            {config && (
              <div className="grid md:grid-cols-[200px_1fr] gap-8">
                <nav className="flex md:flex-col gap-1 overflow-x-auto md:overflow-visible pb-2 md:pb-0 min-w-0" role="tablist">
                  {categoryList.map((cat) => {
                    const meta = categoryMeta(cat);
                    const enabled = config.categories[cat];
                    const isActive = cat === activeCategory;
                    return (
                      <button
                        key={cat}
                        role="tab"
                        aria-selected={isActive}
                        onClick={() => setActiveCategory(cat)}
                        className={`shrink-0 flex items-center gap-2 px-3 py-2 rounded-md text-sm text-left border-l-2 transition-colors ${
                          isActive
                            ? "glass text-white border-brand"
                            : "text-zinc-400 border-transparent hover:text-white hover:bg-white/[0.04]"
                        }`}
                      >
                        <meta.icon className="w-4 h-4 shrink-0" strokeWidth={2} aria-hidden="true" />
                        <span className="whitespace-nowrap">{meta.label}</span>
                        <span
                          className={`ml-auto w-1.5 h-1.5 rounded-full shrink-0 ${enabled ? "bg-emerald-500" : "bg-white/20"}`}
                          aria-hidden="true"
                        />
                      </button>
                    );
                  })}
                </nav>

                <div className="min-w-0">
                  {activeMeta && activeCategory && (
                    <div className={`surface rounded-xl p-5 flex items-center justify-between gap-4 mb-6 ${failedId === activeCategory ? "border-red-500/40" : ""}`}>
                      <div className="flex items-center gap-3 min-w-0">
                        <activeMeta.icon className="w-5 h-5 text-zinc-400 shrink-0" strokeWidth={2} aria-hidden="true" />
                        <div className="min-w-0">
                          <p className="text-sm font-semibold text-white">{activeMeta.label} module</p>
                          <p className={`text-xs ${failedId === activeCategory ? "text-red-400" : "text-zinc-400"}`}>
                            {failedId === activeCategory
                              ? "Couldn't save - try again."
                              : activeEnabled
                              ? "Enabled - commands below can be toggled individually."
                              : "Disabled - every command below is off."}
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
                      <div key={cmd.name} className={`list-row ${failedId === cmd.name ? "border-red-500/40" : ""}`}>
                        <div className="min-w-0">
                          <code className="text-sm text-white font-mono">{cmd.name}</code>
                          <p className={`text-xs truncate ${failedId === cmd.name ? "text-red-400" : "text-zinc-400"}`}>
                            {failedId === cmd.name ? "Couldn't save - try again." : cmd.description}
                          </p>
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
