"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, ArrowRight, Check, LayoutGrid, Sparkles } from "lucide-react";
import AppShell from "./AppShell";
import { useSession } from "../lib/useSession";
import { useServerOverview, type FeatureStatus } from "../lib/useServerOverview";
import { cachedGuild } from "../lib/guildCache";
import { OVERVIEW_FEATURES, guildHref, navItem } from "../lib/dashboardNav";
import SignInButton from "./SignInButton";

/** The three settings worth doing first on a brand-new server. */
const FIRST_RUN = ["log", "prefix", "sticky"];

function FeatureCard({ status, guildId }: { status: FeatureStatus; guildId: string | null }) {
  const item = navItem(status.key);
  if (!item) return null;

  if (status.state === "loading") {
    return <div className="skeleton h-[5.5rem]" aria-label={`Loading ${item.label}`} />;
  }

  const broken = status.state === "error";

  return (
    <Link prefetch={false}
      href={guildHref(guildId, item.path)}
      className="card-link group flex flex-col justify-between gap-3 p-4"
      aria-label={`${item.label} - ${status.summary}`}
    >
      <div className="flex items-start gap-2.5">
        <span
          className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border ${
            status.active ? "border-brand/25 bg-brand-dim" : "border-line bg-surface-2"
          }`}
        >
          <item.icon
            className={`h-3.5 w-3.5 ${status.active ? "text-brand" : "text-ink-3"}`}
            strokeWidth={2}
            aria-hidden="true"
          />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-medium text-ink">{item.label}</span>
          <span className={`block truncate text-[13px] ${broken ? "text-danger" : "text-ink-2"}`}>
            {status.summary}
          </span>
        </span>
      </div>

      <div className="flex items-center justify-between gap-3">
        {/* Configured vs. untouched is the question this page exists to answer,
            so it gets an explicit pill rather than only a colour cue. */}
        <span className={status.active ? "badge-ok" : "badge-neutral"}>
          {broken ? "Unavailable" : status.active ? "Configured" : "Not set up"}
        </span>
        <ArrowRight
          className="h-3.5 w-3.5 shrink-0 text-ink-3 transition-transform duration-fast ease-out group-hover:translate-x-0.5 group-hover:text-ink-2"
          aria-hidden="true"
        />
      </div>
    </Link>
  );
}

export default function DashboardOverviewClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { signOut } = useSession();
  const { session, config, configError, features, modules, done, configuredCount, isFresh } =
    useServerOverview(guildId);
  const [cached, setCached] = useState<{ name: string; icon_url: string | null } | null>(null);

  useEffect(() => setCached(cachedGuild(guildId)), [guildId]);

  const guildName = config?.guild?.name ?? cached?.name;
  const total = OVERVIEW_FEATURES.length;

  return (
    <AppShell
      guildId={guildId}
      guildName={guildName}
      guildIconUrl={cached?.icon_url}
      active="overview"
      session={session}
      onSignOut={signOut}
    >
      <div className="page-x py-8 sm:py-10">
        <div className="mx-auto max-w-4xl">
          <header className="mb-8">
            <h1 className="h-page">{guildName ?? "Server overview"}</h1>
            <p className="mt-2 text-sm text-ink-2">
              Everything Tether is doing in this server, and what&apos;s still untouched.
            </p>
          </header>

          {session === null && (
            <div className="card p-6">
              <h2 className="font-display text-lg font-bold text-ink">Sign in to continue</h2>
              <p className="mb-5 mt-1.5 text-sm text-ink-2">
                You need to be signed in with Discord to view this server.
              </p>
              <SignInButton />
            </div>
          )}

          {session?.token && !guildId && (
            <div className="msg-error" role="alert">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">
                No server selected.{" "}
                <Link prefetch={false} href="/dashboard" className="font-medium text-brand hover:underline">Choose a server</Link>.
              </span>
            </div>
          )}

          {session?.token && guildId && (
            <div className="space-y-8">
              {/* ── Modules summary ─────────────────────────────────────── */}
              <section>
                {configError ? (
                  <div className="msg-error" role="alert">
                    <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                    <span className="text-ink">{configError}</span>
                  </div>
                ) : !modules ? (
                  <div className="skeleton h-[5.25rem]" aria-label="Loading modules" />
                ) : (
                  <Link prefetch={false} href={guildHref(guildId, "/modules")} className="card-link group flex flex-wrap items-center gap-5 p-5">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-line bg-surface-2">
                      <LayoutGrid className="h-5 w-5 text-brand" strokeWidth={2} aria-hidden="true" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-medium text-ink">Modules &amp; commands</span>
                      <span className="block text-[13px] text-ink-2">
                        <span className="tabular-nums text-ink">{modules.enabled}</span> of{" "}
                        <span className="tabular-nums">{modules.total}</span> modules on ·{" "}
                        <span className="tabular-nums text-ink">{modules.commandsEnabled}</span> of{" "}
                        <span className="tabular-nums">{modules.commandsTotal}</span> commands available
                      </span>
                    </span>
                    {/* Proportional bar: reads faster than the numbers alone. */}
                    <span className="flex w-full items-center gap-3 sm:w-auto">
                      <span
                        className="h-1.5 w-full min-w-[6rem] overflow-hidden rounded-full bg-surface-3 sm:w-28"
                        aria-hidden="true"
                      >
                        <span
                          className="block h-full rounded-full bg-brand transition-[width] duration-500 ease-out"
                          style={{ width: `${Math.round((modules.commandsEnabled / Math.max(modules.commandsTotal, 1)) * 100)}%` }}
                        />
                      </span>
                      <ArrowRight
                        className="h-3.5 w-3.5 shrink-0 text-ink-3 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                        aria-hidden="true"
                      />
                    </span>
                  </Link>
                )}
              </section>

              {/* ── First-run path ──────────────────────────────────────────
                  Only for a server where nothing is configured. Once anything
                  is set up this disappears rather than nagging. */}
              {isFresh && (
                <section className="card overflow-hidden">
                  <div className="flex items-start gap-3 border-b border-line p-5">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-brand/25 bg-brand-dim">
                      <Sparkles className="h-4 w-4 text-brand" strokeWidth={2} aria-hidden="true" />
                    </span>
                    <div>
                      <h2 className="font-display text-base font-bold text-ink">Start here</h2>
                      <p className="mt-1 text-[13px] text-ink-2">
                        Nothing is configured yet. These three take about a minute each.
                      </p>
                    </div>
                  </div>
                  <ol className="divide-y divide-line-soft">
                    {FIRST_RUN.map((key, i) => {
                      const item = navItem(key);
                      if (!item) return null;
                      return (
                        <li key={key}>
                          <Link prefetch={false}
                            href={guildHref(guildId, item.path)}
                            className="group flex items-center gap-3 px-5 py-3 transition-colors duration-fast hover:bg-surface-2"
                          >
                            <span className="w-4 shrink-0 font-mono text-xs text-ink-3">{i + 1}</span>
                            <span className="min-w-0 flex-1">
                              <span className="block text-sm font-medium text-ink">{item.label}</span>
                              <span className="block text-[13px] text-ink-2">{item.hint}</span>
                            </span>
                            <ArrowRight
                              className="h-3.5 w-3.5 shrink-0 text-ink-3 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                              aria-hidden="true"
                            />
                          </Link>
                        </li>
                      );
                    })}
                  </ol>
                </section>
              )}

              {/* ── Feature status grid ─────────────────────────────────── */}
              <section>
                <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                  <h2 className="rule-heading flex-1">Features</h2>
                  {done && (
                    <span className="flex shrink-0 items-center gap-1.5 text-[13px] text-ink-2">
                      {configuredCount === total && <Check className="h-3.5 w-3.5 text-ok" aria-hidden="true" />}
                      <span className="tabular-nums text-ink">{configuredCount}</span> of{" "}
                      <span className="tabular-nums">{total}</span> configured
                    </span>
                  )}
                </div>

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {OVERVIEW_FEATURES.map((item) => (
                    <FeatureCard key={item.key} status={features[item.key]} guildId={guildId} />
                  ))}
                </div>
              </section>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
