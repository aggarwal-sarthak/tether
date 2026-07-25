"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { SlowmodeConfigResponse, IdName } from "../lib/types";

export default function DashboardSlowmodeClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, data, setData, error, setError, postConfig } = useGuildConfig<SlowmodeConfigResponse>(
    guildId,
    "slowmode-config",
    "Failed to load adaptive slowmode config."
  );
  const [pending, setPending] = useState<string | null>(null);
  const [newChannel, setNewChannel] = useState("");

  async function remove(channel: IdName) {
    setPending(channel.id);
    setError(null);
    try {
      await postConfig({ channel_id: channel.id, enabled: false });
      setData((prev) =>
        prev
          ? {
              ...prev,
              channels: prev.channels.filter((c) => c.id !== channel.id),
              available_channels: [...prev.available_channels, channel].sort((a, b) => a.name.localeCompare(b.name)),
            }
          : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function add(e: FormEvent) {
    e.preventDefault();
    if (!newChannel) return;
    setPending("add");
    setError(null);
    try {
      await postConfig({ channel_id: newChannel, enabled: true });
      const channel = data?.available_channels.find((c) => c.id === newChannel);
      setData((prev) =>
        prev && channel
          ? {
              ...prev,
              channels: [...prev.channels, channel],
              available_channels: prev.available_channels.filter((c) => c.id !== newChannel),
            }
          : prev
      );
      setNewChannel("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  const atCap = !!data && data.channels.length >= data.max;

  return (
    <DashboardConfigPage
      title="Adaptive slowmode"
      description={`Automatically raises and lowers slowmode based on chat activity. Up to ${data?.max ?? 5} channels.`}
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-lg"
    >
      {data && (
        <div className="space-y-2">
          {data.channels.map((c) => (
            <div key={c.id} className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4">
              <span className="text-sm text-white truncate min-w-0">#{c.name}</span>
              <button
                onClick={() => remove(c)}
                disabled={pending === c.id}
                className="text-xs text-red-400 hover:underline shrink-0 disabled:opacity-50"
              >
                Remove
              </button>
            </div>
          ))}
          {data.channels.length === 0 && <p className="text-sm text-zinc-400">No channels using adaptive slowmode.</p>}

          {atCap ? (
            <p className="text-sm text-zinc-500 pt-2">
              Maximum of {data.max} channels reached. Remove one to add another.
            </p>
          ) : (
            <form onSubmit={add} className="flex gap-2 pt-2">
              <select
                value={newChannel}
                onChange={(e) => setNewChannel(e.target.value)}
                className="flex-1 min-w-0 bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
              >
                <option value="">Select a channel...</option>
                {data.available_channels.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.name}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                disabled={pending === "add" || !newChannel}
                className="btn-primary px-5 rounded-md font-medium text-sm shrink-0 disabled:opacity-50"
              >
                Add
              </button>
            </form>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
