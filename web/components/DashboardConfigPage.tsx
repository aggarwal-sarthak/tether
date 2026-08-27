"use client";

import { useEffect, useState, type ReactNode } from "react";
import { AlertCircle } from "lucide-react";
import AppShell from "./AppShell";
import { useSession } from "../lib/useSession";
import { cachedGuild } from "../lib/guildCache";
import { dashboardLoginUrl } from "../lib/api";
import type { Session } from "../lib/types";

interface DashboardConfigPageProps {
  title: string;
  description: ReactNode;
  /** Matches a GUILD_NAV key so the rail marks the right row. */
  active: string;
  guildId: string | null;
  session: Session | null | undefined;
  error: string | null;
  loading: boolean;
  /** Rendered at the top-right of the page header (e.g. a usage counter). */
  meta?: ReactNode;
  maxWidth?: string;
  children: ReactNode;
}

export default function DashboardConfigPage({
  title,
  description,
  active,
  guildId,
  session,
  error,
  loading,
  meta,
  maxWidth = "max-w-3xl",
  children,
}: DashboardConfigPageProps) {
  const { signOut } = useSession();
  const [guild, setGuild] = useState<{ name: string; icon_url: string | null } | null>(null);

  // localStorage is unavailable during SSG, so resolve it after mount.
  useEffect(() => setGuild(cachedGuild(guildId)), [guildId]);

  const ready = session?.token && guildId && !loading && !error;

  return (
    <AppShell
      guildId={guildId}
      guildName={guild?.name}
      guildIconUrl={guild?.icon_url}
      active={active}
      session={session}
      onSignOut={signOut}
    >
      <div className="page-x py-8 sm:py-10">
        <div className={`${maxWidth} mx-auto`}>
          <header className="mb-8 flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="h-page">{title}</h1>
              <p className="mt-2 max-w-xl text-sm leading-relaxed text-ink-2">{description}</p>
            </div>
            {ready && meta}
          </header>

          {session === undefined && (
            <div className="space-y-3" aria-busy="true" aria-label="Loading">
              <div className="skeleton h-12" />
              <div className="skeleton h-12" />
            </div>
          )}

          {session === null && (
            <div className="card p-6">
              <h2 className="font-display text-lg font-bold text-ink">Sign in to continue</h2>
              <p className="mb-5 mt-1.5 text-sm text-ink-2">
                You need to be signed in with Discord to change this server&apos;s settings.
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
                <a href="/dashboard" className="font-medium text-brand hover:underline">
                  Choose a server
                </a>
                .
              </span>
            </div>
          )}

          {error && (
            <div className="msg-error mb-6" role="alert">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">{error}</span>
            </div>
          )}

          {session?.token && guildId && loading && !error && (
            <div className="space-y-3" aria-busy="true" aria-label="Loading">
              <div className="skeleton h-12" />
              <div className="skeleton h-12" />
              <div className="skeleton h-12 w-2/3" />
            </div>
          )}

          {children}
        </div>
      </div>
    </AppShell>
  );
}
