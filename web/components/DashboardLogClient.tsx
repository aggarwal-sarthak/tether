"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { LogConfigResponse } from "../lib/types";

export default function DashboardLogClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<LogConfigResponse>(
    guildId,
    "log-config",
    "Failed to load logging config."
  );
  const [pending, setPending] = useState<string | null>(null);

  async function setChannel(type: string, channelId: string) {
    setPending(type);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/log-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type, channel_id: channelId || null }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't update that event. Try again.");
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
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  return (
    <DashboardConfigPage
      title="Logging"
      description={<>Pick a channel for each event. Leave one as &ldquo;Not set&rdquo; to skip logging it.</>}
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-3xl"
    >
      {data && (
        <div className="space-y-8">
          {data.categories.map((cat) => (
            <div key={cat.name}>
              <div className="flex items-center gap-2 mb-3">
                <span className="text-sm font-medium text-zinc-400">{cat.name}</span>
                <div className="h-px flex-1 bg-white/10 ml-2" />
              </div>
              <div className="space-y-2">
                {cat.types.map((t) => (
                  <div
                    key={t.type}
                    className="list-row"
                  >
                    <span className="text-sm text-white truncate min-w-0 flex-1">{t.label}</span>
                    <Select
                      value={t.channel_id ?? ""}
                      disabled={pending === t.type}
                      onChange={(e) => setChannel(t.type, e.target.value)}
                      className="shrink-0 max-w-[180px]"
                    >
                      <option value="">Not set</option>
                      {data.channels.map((c) => (
                        <option key={c.id} value={c.id}>
                          #{c.name}
                        </option>
                      ))}
                    </Select>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </DashboardConfigPage>
  );
}
