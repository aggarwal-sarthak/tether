"use client";

import { useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Hash } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { LogConfigResponse } from "../lib/types";

export default function DashboardLogClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<LogConfigResponse>(
    guildId,
    "log-config",
    "Couldn't load the logging settings."
  );
  const [pending, setPending] = useState<string | null>(null);

  const routed = useMemo(
    () => data?.categories.reduce((n, c) => n + c.types.filter((t) => t.channel_id).length, 0) ?? 0,
    [data]
  );
  const total = useMemo(() => data?.categories.reduce((n, c) => n + c.types.length, 0) ?? 0, [data]);

  async function setChannel(type: string, label: string, channelId: string) {
    setPending(type);
    setError(null);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/log-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type, channel_id: channelId || null }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't update that event.");
      setData((prev) =>
        prev
          ? {
              ...prev,
              categories: prev.categories.map((cat) => ({
                ...cat,
                types: cat.types.map((t) => (t.type === type ? { ...t, channel_id: channelId || null } : t)),
              })),
            }
          : prev
      );
      const channel = data?.channels.find((c) => c.id === channelId);
      toast(channel ? `${label} → #${channel.name}` : `${label} logging turned off.`);
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  return (
    <DashboardConfigPage
      title="Logging"
      description="Send each event to a channel of your choice. Anything left unset simply isn't logged."
      active="log"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-3xl"
      meta={
        <span className="badge-neutral tabular-nums">
          {routed} of {total} routed
        </span>
      }
    >
      {data && (
        <div className="space-y-8">
          {data.categories.map((cat) => (
            <section key={cat.name}>
              <h2 className="rule-heading mb-3">{cat.name}</h2>
              <div className="stack">
                {cat.types.map((t) => (
                  <div key={t.type} className="stack-row">
                    <div className="flex min-w-0 flex-1 items-center gap-2.5">
                      {/* A filled dot means this event is actually going somewhere. */}
                      <span
                        className={`h-1.5 w-1.5 shrink-0 rounded-full ${t.channel_id ? "bg-ok" : "bg-line-strong"}`}
                        aria-hidden="true"
                      />
                      <span className="truncate text-sm text-ink">{t.label}</span>
                    </div>
                    <label className="sr-only" htmlFor={`log-${t.type}`}>
                      Channel for {t.label}
                    </label>
                    <Select
                      id={`log-${t.type}`}
                      value={t.channel_id ?? ""}
                      disabled={pending === t.type}
                      onChange={(e) => setChannel(t.type, t.label, e.target.value)}
                      className="w-full shrink-0 sm:w-56"
                    >
                      <option value="">Not logged</option>
                      {data.channels.map((c) => (
                        <option key={c.id} value={c.id}>
                          #{c.name}
                        </option>
                      ))}
                    </Select>
                  </div>
                ))}
              </div>
            </section>
          ))}

          {data.channels.length === 0 && (
            <p className="flex items-center gap-2 text-sm text-ink-3">
              <Hash className="h-4 w-4" aria-hidden="true" />
              Tether can&apos;t see any text channels in this server.
            </p>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
