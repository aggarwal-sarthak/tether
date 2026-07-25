import { useEffect, useState } from "react";
import { BadgeCheck } from "lucide-react";
import StatCounter from "./StatCounter";
import type { Stats } from "../lib/types";

function formatTimestamp(date: Date): string {
  const time = date.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
  return `Today at ${time}`;
}

interface DiscordPreviewProps {
  stats: Stats | null;
}

export default function DiscordPreview({ stats }: DiscordPreviewProps) {
  const [timestamp, setTimestamp] = useState<string | null>(null);

  useEffect(() => {
    setTimestamp(formatTimestamp(new Date()));
  }, []);

  return (
    <div className="surface rounded-xl overflow-hidden" aria-hidden="true">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-zinc-800">
        <div className="flex gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-zinc-700" />
          <span className="w-2.5 h-2.5 rounded-full bg-zinc-700" />
          <span className="w-2.5 h-2.5 rounded-full bg-zinc-700" />
        </div>
        <span className="ml-3 text-xs text-zinc-400 font-medium">#general</span>
      </div>

      <div className="p-5">
        <div className="flex items-start gap-3">
          {stats?.avatar_url ? (
            <img src={stats.avatar_url} alt="" className="w-8 h-8 rounded-full object-cover shrink-0" />
          ) : (
            <div className="w-8 h-8 rounded-full bg-zinc-800 flex items-center justify-center shrink-0 overflow-hidden">
              <img src="/typhonbot.png" alt="" className="w-5 h-5 object-contain" />
            </div>
          )}
          <div className="flex-1 min-w-0">
            <div className="flex items-baseline gap-2 flex-wrap">
              <span className="font-semibold text-sm text-white">Tether</span>
              <span className="flex items-center gap-0.5 text-[10px] bg-zinc-800 text-zinc-400 px-1.5 py-0.5 rounded font-medium">
                BOT
                <BadgeCheck className="w-2.5 h-2.5 text-[#5865F2] fill-current" strokeWidth={2.5} />
              </span>
              <span className="text-xs text-zinc-600">{timestamp ?? " "}</span>
            </div>

            <div className="mt-3 rounded-lg border border-zinc-800 bg-black/40 p-4">
              <p className="text-xs text-zinc-400 mb-3 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                Live Stats
              </p>
              <div className="grid grid-cols-3 gap-3 text-center">
                <div>
                  <div className="text-lg font-semibold text-white">
                    <StatCounter value={stats?.guilds ?? null} />
                  </div>
                  <div className="text-[10px] text-zinc-400 uppercase tracking-wide mt-0.5">Servers</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">{stats ? `${stats.latency_ms}ms` : "-"}</div>
                  <div className="text-[10px] text-zinc-400 uppercase tracking-wide mt-0.5">Latency</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">{stats ? stats.uptime : "-"}</div>
                  <div className="text-[10px] text-zinc-400 uppercase tracking-wide mt-0.5">Uptime</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
