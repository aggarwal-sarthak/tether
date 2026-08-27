"use client";

import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, Search, SearchX, SlidersHorizontal } from "lucide-react";
import AppShell from "./AppShell";
import Switch from "./Switch";
import EmptyState from "./EmptyState";
import Cmd from "./Cmd";
import { useGuildConfig } from "../lib/useGuildConfig";
import { useSession } from "../lib/useSession";
import { cachedGuild } from "../lib/guildCache";
import { CATEGORY_ORDER, categoryMeta } from "../lib/categories";
import { guildHref } from "../lib/dashboardNav";
import { dashboardLoginUrl } from "../lib/api";
import { toast } from "../lib/toast";
import type { GuildConfigResponse, CommandEntry } from "../lib/types";

/** Commands with a dedicated settings page in the rail. */
const CONFIGURABLE: Record<string, string> = {
  log: "/log",
  alias: "/alias",
  prefix: "/prefix",
  sticky: "/sticky",
  autonick: "/autonick",
  statusrole: "/statusrole",
  slowmode: "/slowmode",
};

export default function DashboardGuildClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { signOut } = useSession();
  const { session, data: config, setData: setConfig, error, setError, postConfig } =
    useGuildConfig<GuildConfigResponse>(guildId, "config", "Couldn't load this server's configuration.");

  const [pending, setPending] = useState<string | null>(null);
  const [activeCategory, setActiveCategory] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [cached, setCached] = useState<{ name: string; icon_url: string | null } | null>(null);

  useEffect(() => setCached(cachedGuild(guildId)), [guildId]);

  useEffect(() => {
    if (config) {
      setActiveCategory(
        (prev) => prev ?? CATEGORY_ORDER.find((c) => c in config.categories) ?? Object.keys(config.categories)[0]
      );
    }
  }, [config]);

  const categoryList = useMemo(() => {
    if (!config) return [];
    const present = Object.keys(config.categories);
    return [...CATEGORY_ORDER.filter((c) => present.includes(c)), ...present.filter((c) => !CATEGORY_ORDER.includes(c))];
  }, [config]);

  const term = search.trim().toLowerCase();

  const activeCommands = useMemo(() => {
    if (!config || !activeCategory) return [];
    return config.commands
      .filter((c) => c.category === activeCategory)
      .filter((c) => !term || c.name.toLowerCase().includes(term) || (c.description || "").toLowerCase().includes(term));
  }, [config, activeCategory, term]);

  const enabledCount = useMemo(
    () => (config && activeCategory ? config.commands.filter((c) => c.category === activeCategory && c.enabled).length : 0),
    [config, activeCategory]
  );
  const totalInCategory = useMemo(
    () => (config && activeCategory ? config.commands.filter((c) => c.category === activeCategory).length : 0),
    [config, activeCategory]
  );

  async function setCategoryEnabled(category: string, enabled: boolean) {
    setPending(category);
    setError(null);
    try {
      await postConfig({ category, enabled });
      setConfig((prev) => (prev ? { ...prev, categories: { ...prev.categories, [category]: enabled } } : prev));
      toast(`${categoryMeta(category).label} module ${enabled ? "enabled" : "disabled"}.`);
    } catch {
      toast(`Couldn't update the ${categoryMeta(category).label} module.`, "error");
    } finally {
      setPending(null);
    }
  }

  async function toggleCommand(cmd: CommandEntry) {
    setPending(cmd.name);
    setError(null);
    try {
      await postConfig({ command: cmd.name, enabled: !cmd.enabled });
      setConfig((prev) =>
        prev
          ? { ...prev, commands: prev.commands.map((c) => (c.name === cmd.name ? { ...c, enabled: !cmd.enabled } : c)) }
          : prev
      );
      toast(`/${cmd.name} ${cmd.enabled ? "disabled" : "enabled"}.`);
    } catch {
      toast(`Couldn't update /${cmd.name}.`, "error");
    } finally {
      setPending(null);
    }
  }

  const activeMeta = activeCategory ? categoryMeta(activeCategory) : null;
  const categoryEnabled = activeCategory ? config?.categories[activeCategory] : true;

  return (
    <AppShell
      guildId={guildId}
      guildName={config?.guild?.name ?? cached?.name}
      guildIconUrl={cached?.icon_url}
      active="overview"
      session={session}
      onSignOut={signOut}
    >
      <div className="page-x py-8 sm:py-10">
        <div className="mx-auto max-w-4xl">
          <header className="mb-8">
            <h1 className="h-page">Modules &amp; commands</h1>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-ink-2">
              Turn a whole module off, or disable individual commands inside it. Changes apply immediately.
            </p>
          </header>

          {session === null && (
            <div className="card p-6">
              <h2 className="font-display text-lg font-bold text-ink">Sign in to continue</h2>
              <p className="mb-5 mt-1.5 text-sm text-ink-2">
                You need to be signed in with Discord to manage this server.
              </p>
              <a href={dashboardLoginUrl()} className="btn-primary btn-md">
                Sign in with Discord
              </a>
            </div>
          )}

          {session?.token && !guildId && (
            <div className="msg-error" role="alert">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">
                No server selected.{" "}
                <a href="/dashboard" className="font-medium text-brand hover:underline">Choose a server</a>.
              </span>
            </div>
          )}

          {error && (
            <div className="msg-error mb-6" role="alert">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">{error}</span>
            </div>
          )}

          {session?.token && guildId && !config && !error && (
            <div aria-busy="true" aria-label="Loading">
              <div className="mb-6 flex gap-2 overflow-hidden">
                {[0, 1, 2, 3, 4].map((i) => (
                  <div key={i} className="skeleton h-9 w-28 shrink-0" />
                ))}
              </div>
              <div className="skeleton mb-4 h-[4.5rem]" />
              <div className="space-y-2">
                {[0, 1, 2, 3, 4].map((i) => (
                  <div key={i} className="skeleton h-14" />
                ))}
              </div>
            </div>
          )}

          {config && (
            <>
              {/* Module strip. A row of tabs beats a sidebar-within-a-sidebar,
                  and the dot carries enabled state without a second control. */}
              <div
                className="-mx-5 mb-6 flex gap-2 overflow-x-auto px-5 pb-1 no-scrollbar mask-fade-x sm:mx-0 sm:px-0"
                role="tablist"
                aria-label="Modules"
              >
                {categoryList.map((cat) => {
                  const meta = categoryMeta(cat);
                  const on = config.categories[cat];
                  const isActive = cat === activeCategory;
                  return (
                    <button
                      key={cat}
                      role="tab"
                      aria-selected={isActive}
                      onClick={() => setActiveCategory(cat)}
                      className={`inline-flex h-9 shrink-0 items-center gap-2 rounded-lg border px-3 text-[13px] font-medium transition-colors duration-fast ease-out ${
                        isActive
                          ? "border-line-strong bg-surface-2 text-ink"
                          : "border-line text-ink-2 hover:bg-surface-1 hover:text-ink"
                      }`}
                    >
                      <meta.icon className={`h-4 w-4 ${isActive ? "text-brand" : ""}`} strokeWidth={2} aria-hidden="true" />
                      {meta.label}
                      <span
                        className={`h-1.5 w-1.5 rounded-full ${on ? "bg-ok" : "bg-line-strong"}`}
                        aria-hidden="true"
                      />
                      <span className="sr-only">{on ? "enabled" : "disabled"}</span>
                    </button>
                  );
                })}
              </div>

              {activeMeta && activeCategory && (
                <>
                  {/* Module master switch. Its own card so it reads as governing
                      the list below rather than being one more row in it. */}
                  <div className="card mb-4 flex flex-wrap items-center justify-between gap-4 p-4">
                    <div className="flex min-w-0 items-center gap-3">
                      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-surface-2 border border-line">
                        <activeMeta.icon className="h-5 w-5 text-brand" strokeWidth={2} aria-hidden="true" />
                      </span>
                      <div className="min-w-0">
                        <p className="font-medium text-ink">{activeMeta.label}</p>
                        <p className="text-[13px] text-ink-2">
                          {categoryEnabled ? (
                            <>
                              <span className="tabular-nums text-ink">{enabledCount}</span> of{" "}
                              <span className="tabular-nums">{totalInCategory}</span> commands enabled
                            </>
                          ) : (
                            "Module off — every command below is disabled"
                          )}
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={!!categoryEnabled}
                      busy={pending === activeCategory}
                      onChange={(v) => setCategoryEnabled(activeCategory, v)}
                      label={`Toggle ${activeMeta.label} module`}
                    />
                  </div>

                  {totalInCategory > 8 && (
                    <div className="relative mb-3">
                      <label htmlFor="cmd-filter" className="sr-only">Filter commands in this module</label>
                      <Search
                        className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3"
                        aria-hidden="true"
                      />
                      <input
                        id="cmd-filter"
                        type="search"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        placeholder={`Filter ${totalInCategory} commands...`}
                        className="field pl-9"
                      />
                    </div>
                  )}

                  {activeCommands.length === 0 ? (
                    <EmptyState
                      icon={SearchX}
                      message={term ? `No command matches "${search.trim()}".` : "This module has no commands."}
                      action={
                        term && (
                          <button onClick={() => setSearch("")} className="btn-secondary btn-sm">
                            Clear filter
                          </button>
                        )
                      }
                    />
                  ) : (
                    <div className={`stack ${categoryEnabled ? "" : "opacity-60"}`}>
                      {activeCommands.map((cmd) => (
                        <div key={cmd.name} className="stack-row">
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <Cmd name={cmd.name} />
                              {cmd.permissions?.length > 0 && (
                                <span className="badge-warn">{cmd.permissions.join(", ")}</span>
                              )}
                            </div>
                            <p className="mt-1 text-[13px] text-ink-2">{cmd.description}</p>
                          </div>
                          <div className="flex shrink-0 items-center gap-2">
                            {CONFIGURABLE[cmd.name] && (
                              <a
                                href={guildHref(guildId, CONFIGURABLE[cmd.name])}
                                className="btn-ghost btn-xs"
                                aria-label={`Configure ${cmd.name}`}
                              >
                                <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
                                Configure
                              </a>
                            )}
                            <Switch
                              checked={cmd.enabled && !!categoryEnabled}
                              disabled={!categoryEnabled}
                              busy={pending === cmd.name}
                              onChange={() => toggleCommand(cmd)}
                              label={`Toggle ${cmd.name}`}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
            </>
          )}
        </div>
      </div>
    </AppShell>
  );
}
