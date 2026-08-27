"use client";

import { useEffect, useState } from "react";
import { Hash } from "lucide-react";
import { BRAND_COLOR } from "../lib/theme";
import type { Stats } from "../lib/types";

interface DiscordPreviewProps {
  stats: Stats | null;
}

/**
 * The most honest product shot available: the bot's actual /stats reply,
 * rendered the way Discord renders it — accent bar, author row, field grid.
 * Numbers are live, so the hero doubles as a status indicator.
 *
 * aria-hidden: it's a picture of the product, and every fact in it is stated
 * in real text elsewhere on the page.
 */
export default function DiscordPreview({ stats }: DiscordPreviewProps) {
  const [time, setTime] = useState<string | null>(null);

  // Rendered after mount only: the server has no idea what time it is for you,
  // and a mismatch would be a hydration error.
  useEffect(() => {
    setTime(new Date().toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }));
  }, []);

  const fields = [
    { label: "Servers", value: stats?.guilds != null ? stats.guilds.toLocaleString() : "—" },
    { label: "Latency", value: stats?.latency_ms != null ? `${stats.latency_ms}ms` : "—" },
    { label: "Uptime", value: stats?.uptime ?? "—" },
  ];

  return (
    <div className="overflow-hidden rounded-xl border border-line bg-[#0e0e12] shadow-pop" aria-hidden="true">
      <div className="flex items-center gap-2 border-b border-line px-3.5 py-2.5">
        <Hash className="h-4 w-4 text-ink-3" strokeWidth={2.5} />
        <span className="text-[13px] font-medium text-ink-2">general</span>
      </div>

      <div className="p-4">
        <div className="flex items-start gap-3">
          <img
            src={stats?.avatar_url || "/typhonbot.png"}
            alt=""
            width={36}
            height={36}
            className="h-9 w-9 shrink-0 rounded-full bg-surface-2 object-cover"
          />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="text-[15px] font-medium text-ink">Tether</span>
              <span className="rounded bg-[#5865F2] px-1 py-px text-[10px] font-semibold uppercase leading-tight text-white">
                Bot
              </span>
              <span className="text-[11px] text-ink-3">Today at {time ?? "--:--"}</span>
            </div>

            {/* Discord embed: 4px accent bar, then content. */}
            <div className="mt-2 flex overflow-hidden rounded border-l-4 border-brand bg-[#141419]">
              <div className="min-w-0 flex-1 p-3.5">
                <p className="text-[13px] font-semibold text-ink">Tether — System Status</p>
                <p className="mt-1 flex items-center gap-1.5 text-xs text-ink-2">
                  <span className="h-1.5 w-1.5 rounded-full" style={{ background: "#3ddc97" }} />
                  All systems operational
                </p>

                <div className="mt-3 grid grid-cols-3 gap-3">
                  {fields.map((f) => (
                    <div key={f.label} className="min-w-0">
                      <p className="text-[11px] font-semibold text-ink">{f.label}</p>
                      <p className="truncate font-mono text-[13px] tabular-nums text-ink-2">{f.value}</p>
                    </div>
                  ))}
                </div>

                <p className="mt-3 border-t border-line-soft pt-2 text-[11px] text-ink-3">
                  <span style={{ color: BRAND_COLOR }}>/</span>stats · free forever
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
