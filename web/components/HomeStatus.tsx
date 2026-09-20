"use client";

import StatCounter from "./StatCounter";
import { useStats, formatCount } from "../lib/stats";
import { useFavicon } from "../lib/useFavicon";

/**
 * A bot's most urgent question is "is it up right now?", so the numbers read as
 * a status line, not decorative stat cards.
 *
 * When /stats is unreachable the line says so. Claiming "Operational" while the
 * API that would prove it is down is the one thing this strip must never do.
 */
export default function HomeStatus() {
  const { stats, failed } = useStats();
  useFavicon(stats?.avatar_url);

  return (
    <section id="stats" className="rule scroll-mt-24">
      <div className="shell py-5">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-4">
          <div className="flex items-center gap-2.5">
            {failed ? (
              <span className="h-2 w-2 shrink-0 rounded-full bg-line-strong" aria-hidden="true" />
            ) : (
              <span className="relative flex h-2 w-2 shrink-0" aria-hidden="true">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok opacity-60" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-ok" />
              </span>
            )}
            <div className="min-w-0">
              <dd className="font-display text-lg font-bold leading-tight text-ink">
                {failed ? "Unavailable" : "Operational"}
              </dd>
              <dt className="text-xs text-ink-3">Live status</dt>
            </div>
          </div>
          {[
            { label: "Servers", node: <StatCounter value={stats?.guilds ?? null} /> },
            { label: "Members", node: formatCount(stats?.members) },
            { label: "Response time", node: stats?.latency_ms != null ? `${stats.latency_ms}ms` : "-" },
          ].map((s) => (
            <div key={s.label} className="min-w-0">
              <dd className="font-display text-lg font-bold leading-tight tabular-nums text-ink">{s.node}</dd>
              <dt className="text-xs text-ink-3">{s.label}</dt>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
