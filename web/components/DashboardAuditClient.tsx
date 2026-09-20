"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowRight, History, Inbox, Clock } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import EmptyState from "./EmptyState";
import { useSession } from "../lib/useSession";
import { navItem, guildHref } from "../lib/dashboardNav";
import type { AuditEntry, AuditResponse } from "../lib/types";

const PAGE_SIZE = 50;

/** Relative for anything recent, absolute once "34 days ago" stops being useful. */
function when(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "";
  const seconds = Math.round((then - Date.now()) / 1000);
  const units: Array<[Intl.RelativeTimeFormatUnit, number]> = [
    ["second", 60],
    ["minute", 60],
    ["hour", 24],
    ["day", 7],
  ];
  let value = seconds;
  for (const [unit, step] of units) {
    if (Math.abs(value) < step) {
      return new Intl.RelativeTimeFormat(undefined, { numeric: "auto" }).format(Math.round(value), unit);
    }
    value /= step;
  }
  return new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

function Row({ entry, guildId }: { entry: AuditEntry; guildId: string | null }) {
  const item = navItem(entry.setting);
  const Icon = item?.icon ?? History;
  const actor = entry.actor?.username ?? "Tether";

  return (
    <li className="stack-row items-start">
      <div className="flex min-w-0 flex-1 items-start gap-3">
        <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-line bg-surface-2">
          <Icon className="h-3.5 w-3.5 text-ink-3" strokeWidth={2} aria-hidden="true" />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-sm text-ink-2">
            <span className="font-medium text-ink">{actor}</span> {entry.action}{" "}
            <span className="text-ink">{entry.detail}</span>
            {entry.source === "discord" && <span className="badge-neutral ml-2">via Discord</span>}
          </p>

          {/* Only shown when both sides exist: "set a prefix" needs no arrow. */}
          {entry.before != null && entry.after != null && (
            <p className="mt-1 flex flex-wrap items-center gap-1.5 font-mono text-[12px] text-ink-3">
              <span className="rounded border border-line bg-surface-2 px-1.5 py-0.5 line-through">{entry.before}</span>
              <ArrowRight className="h-3 w-3" aria-hidden="true" />
              <span className="rounded border border-line bg-surface-2 px-1.5 py-0.5 text-ink-2">{entry.after}</span>
            </p>
          )}

          {item && (
            <Link
              prefetch={false}
              href={guildHref(guildId, item.path)}
              className="mt-1 inline-block text-[12px] text-ink-3 transition-colors hover:text-brand"
            >
              {item.label}
            </Link>
          )}
        </div>
      </div>

      <time
        dateTime={entry.at}
        title={new Date(entry.at).toLocaleString()}
        className="shrink-0 whitespace-nowrap text-[12px] tabular-nums text-ink-3"
      >
        {when(entry.at)}
      </time>
    </li>
  );
}

export default function DashboardAuditClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch } = useSession();

  const [entries, setEntries] = useState<AuditEntry[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [unavailable, setUnavailable] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(
    async (after?: string) => {
      const qs = new URLSearchParams({ limit: String(PAGE_SIZE) });
      if (after) qs.set("cursor", after);
      const res = await authedFetch(`/dashboard/guilds/${guildId}/audit?${qs.toString()}`);

      // The endpoint may not be deployed yet. That is not an error the admin
      // caused, so it reads as "not available", not "something went wrong".
      if (res.status === 404 || res.status === 501) {
        setUnavailable(true);
        return;
      }
      if (!res.ok) throw new Error("Couldn't load the audit log.");

      const data: AuditResponse = await res.json();
      setEntries((prev) => (after && prev ? [...prev, ...data.entries] : data.entries));
      setCursor(data.next_cursor);
    },
    [authedFetch, guildId]
  );

  useEffect(() => {
    if (!session?.token || !guildId) return;
    let cancelled = false;
    load().catch((e) => {
      if (!cancelled) setError((e as Error).message);
    });
    return () => {
      cancelled = true;
    };
  }, [session, guildId, load]);

  async function loadMore() {
    if (!cursor) return;
    setLoadingMore(true);
    try {
      await load(cursor);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoadingMore(false);
    }
  }

  return (
    <DashboardConfigPage
      title="Audit log"
      description="Every change to this server's Tether settings, newest first - from the dashboard and from Discord commands."
      active="audit"
      guildId={guildId}
      session={session}
      error={error}
      loading={!entries && !unavailable}
      maxWidth="max-w-3xl"
      meta={
        entries && entries.length > 0 ? (
          <span className="badge-neutral tabular-nums">
            {entries.length}
            {cursor ? "+" : ""} change{entries.length === 1 ? "" : "s"}
          </span>
        ) : null
      }
    >
      {unavailable && (
        <EmptyState
          icon={Clock}
          title="Not available yet"
          message="Audit logging hasn't been enabled for Tether yet. Once it is, every settings change on this server will appear here automatically."
        />
      )}

      {entries?.length === 0 && (
        <EmptyState
          icon={Inbox}
          title="No changes recorded"
          message="Nothing has been changed on this server since audit logging started."
        />
      )}

      {entries && entries.length > 0 && (
        <>
          <ul className="stack">
            {entries.map((entry) => (
              <Row key={entry.id} entry={entry} guildId={guildId} />
            ))}
          </ul>

          {cursor && (
            <button onClick={loadMore} disabled={loadingMore} className="btn-secondary btn-sm mt-4">
              {loadingMore ? "Loading..." : "Load older changes"}
            </button>
          )}
        </>
      )}
    </DashboardConfigPage>
  );
}
