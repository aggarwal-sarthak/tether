"use client";

import { useEffect, useState } from "react";
import { AlertCircle, ArrowRight, Plus, Search, ServerOff } from "lucide-react";
import { Wordmark } from "./Navbar";
import Toaster from "./Toaster";
import EmptyState from "./EmptyState";
import { dashboardLoginUrl, INVITE_URL } from "../lib/api";
import { useSession } from "../lib/useSession";
import { cacheGuilds } from "../lib/guildCache";
import type { DashboardGuild } from "../lib/types";

function initials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (words.length <= 1) return (words[0]?.[0] ?? "?").toUpperCase();
  return words.slice(0, 2).map((w) => w[0]).join("").toUpperCase();
}

/**
 * Server picker. Deliberately not inside AppShell: there's no server context to
 * show yet, so a rail full of per-server settings would be dead weight.
 */
export default function DashboardClient() {
  const { session, authedFetch, signOut } = useSession();
  const [guilds, setGuilds] = useState<DashboardGuild[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (!session?.token) return;
    authedFetch("/dashboard/guilds")
      .then((r) => {
        if (r.status === 401) throw new Error("Your session expired. Sign in again.");
        if (!r.ok) throw new Error("Couldn't load your servers.");
        return r.json();
      })
      .then((list: DashboardGuild[]) => {
        setGuilds(list);
        // Lets every settings page name the server you're editing.
        cacheGuilds(list);
      })
      .catch((e) => setError(e.message));
  }, [session, authedFetch]);

  const term = query.trim().toLowerCase();
  const shown = guilds?.filter((g) => !term || g.name.toLowerCase().includes(term)) ?? null;
  // A search box over four servers is noise; over thirty it's essential.
  const showSearch = (guilds?.length ?? 0) > 8;

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-line">
        <div className="shell flex h-14 items-center justify-between gap-4">
          <a href="/" className="rounded-md">
            <Wordmark />
            <span className="sr-only">Tether home</span>
          </a>
          {session?.token && (
            <div className="flex items-center gap-3">
              <span className="hidden text-sm text-ink-2 sm:inline">{session.user?.username}</span>
              <button
                onClick={() => {
                  signOut();
                  setGuilds(null);
                }}
                className="btn-ghost btn-sm"
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>

      <main id="main" className="flex-1">
        <div className="shell py-10 sm:py-14">
          <div className="mx-auto max-w-3xl">
            <h1 className="h-page">Your servers</h1>
            <p className="mt-2 text-sm text-ink-2">
              Pick a server to configure modules, commands, logging, and more.
            </p>

            <div className="mt-8">
              {session === undefined && (
                <div className="space-y-2" aria-busy="true" aria-label="Loading">
                  {[0, 1, 2].map((i) => (
                    <div key={i} className="skeleton h-[4.25rem]" />
                  ))}
                </div>
              )}

              {session === null && (
                <div className="card p-6 sm:p-8">
                  <h2 className="font-display text-lg font-bold text-ink">Sign in to continue</h2>
                  <p className="mb-6 mt-1.5 max-w-md text-sm text-ink-2">
                    Tether reads only your username and the servers you administrate. It never posts on your behalf.
                  </p>
                  <a href={dashboardLoginUrl()} className="btn-primary btn-md">
                    Sign in with Discord
                  </a>
                </div>
              )}

              {session?.token && (
                <>
                  {error && (
                    <EmptyState
                      icon={AlertCircle}
                      title="Couldn't load your servers"
                      message={error}
                      action={
                        <button onClick={() => window.location.reload()} className="btn-secondary btn-sm">
                          Try again
                        </button>
                      }
                    />
                  )}

                  {guilds === null && !error && (
                    <div className="space-y-2" aria-busy="true" aria-label="Loading servers">
                      {[0, 1, 2, 3].map((i) => (
                        <div key={i} className="skeleton h-[4.25rem]" />
                      ))}
                    </div>
                  )}

                  {guilds?.length === 0 && (
                    <EmptyState
                      icon={ServerOff}
                      title="No servers yet"
                      message="We couldn't find a server where you're an administrator and Tether is already present."
                      action={
                        <a href={INVITE_URL} className="btn-primary btn-sm">
                          <Plus className="h-4 w-4" aria-hidden="true" />
                          Add Tether to a server
                        </a>
                      }
                    />
                  )}

                  {guilds && guilds.length > 0 && (
                    <>
                      {showSearch && (
                        <div className="relative mb-4">
                          <label htmlFor="guild-search" className="sr-only">Search your servers</label>
                          <Search
                            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3"
                            aria-hidden="true"
                          />
                          <input
                            id="guild-search"
                            type="search"
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="Search servers..."
                            className="field pl-9"
                          />
                        </div>
                      )}

                      {shown?.length === 0 ? (
                        <EmptyState
                          icon={Search}
                          title="No matches"
                          message={`No server matches "${query.trim()}".`}
                          action={
                            <button onClick={() => setQuery("")} className="btn-secondary btn-sm">
                              Clear search
                            </button>
                          }
                        />
                      ) : (
                        <ul className="space-y-2">
                          {shown?.map((guild) => (
                            <li key={guild.id}>
                              <a
                                href={`/dashboard/guild?id=${guild.id}`}
                                className="card-link group flex items-center gap-3.5 p-3.5"
                              >
                                {guild.icon_url ? (
                                  <img
                                    src={guild.icon_url}
                                    alt=""
                                    width={44}
                                    height={44}
                                    loading="lazy"
                                    className="h-11 w-11 shrink-0 rounded-xl object-cover"
                                  />
                                ) : (
                                  <span
                                    className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-surface-3 font-display text-sm font-bold text-ink-2"
                                    aria-hidden="true"
                                  >
                                    {initials(guild.name)}
                                  </span>
                                )}
                                <span className="min-w-0 flex-1">
                                  <span className="block truncate font-medium text-ink">{guild.name}</span>
                                  <span className="block text-[13px] text-ink-3">Configure</span>
                                </span>
                                <ArrowRight
                                  className="h-4 w-4 shrink-0 text-ink-3 transition-transform duration-fast ease-out group-hover:translate-x-0.5 group-hover:text-ink-2"
                                  aria-hidden="true"
                                />
                              </a>
                            </li>
                          ))}
                        </ul>
                      )}

                      <a
                        href={INVITE_URL}
                        className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-dashed border-line-strong px-4 py-3.5 text-sm text-ink-2 transition-colors duration-fast ease-out hover:border-brand/40 hover:bg-surface-1 hover:text-ink"
                      >
                        <Plus className="h-4 w-4" aria-hidden="true" />
                        Add Tether to another server
                      </a>
                    </>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      </main>

      <Toaster />
    </div>
  );
}
