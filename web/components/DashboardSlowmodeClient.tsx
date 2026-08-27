"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { Plus, Timer } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import EmptyState from "./EmptyState";
import ConfirmButton from "./ConfirmButton";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { SlowmodeConfigResponse, IdName } from "../lib/types";

export default function DashboardSlowmodeClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, data, setData, error, setError, postConfig } = useGuildConfig<SlowmodeConfigResponse>(
    guildId,
    "slowmode-config",
    "Couldn't load the adaptive slowmode settings."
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
      toast(`Adaptive slowmode off for #${channel.name}.`);
    } catch (e) {
      toast((e as Error).message, "error");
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
      if (channel) toast(`Adaptive slowmode on for #${channel.name}.`);
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  const atCap = !!data && data.channels.length >= data.max;

  return (
    <DashboardConfigPage
      title="Adaptive slowmode"
      description="Tether watches how fast a channel is moving and raises or lowers its slowmode automatically."
      active="slowmode"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-xl"
      meta={
        data ? (
          <span className={`tabular-nums ${atCap ? "badge-warn" : "badge-neutral"}`}>
            {data.channels.length} of {data.max}
          </span>
        ) : null
      }
    >
      {data && (
        <div className="space-y-4">
          {data.channels.length === 0 ? (
            <EmptyState
              icon={Timer}
              title="No channels yet"
              message="Add a busy channel below and Tether will manage its slowmode for you."
            />
          ) : (
            <div className="stack">
              {data.channels.map((c) => (
                <div key={c.id} className="stack-row">
                  <span className="min-w-0 flex-1 truncate font-mono text-sm text-ink">
                    <span className="text-ink-3">#</span>
                    {c.name}
                  </span>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="badge-ok">Active</span>
                    <ConfirmButton
                      label={`Turn off adaptive slowmode for ${c.name}`}
                      idleText="Turn off"
                      disabled={pending === c.id}
                      onConfirm={() => remove(c)}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}

          {atCap ? (
            <p className="rounded-lg border border-line bg-surface-1 px-4 py-3 text-sm text-ink-2">
              You&apos;ve reached the maximum of {data.max} channels. Turn one off to add another.
            </p>
          ) : (
            <form onSubmit={add} className="flex gap-2">
              <label htmlFor="slowmode-channel" className="sr-only">Channel to manage</label>
              <Select
                id="slowmode-channel"
                value={newChannel}
                onChange={(e) => setNewChannel(e.target.value)}
                className="min-w-0 flex-1"
              >
                <option value="">Select a channel...</option>
                {data.available_channels.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.name}
                  </option>
                ))}
              </Select>
              <button type="submit" disabled={pending === "add" || !newChannel} className="btn-primary btn-md shrink-0">
                <Plus className="h-4 w-4" aria-hidden="true" />
                Add
              </button>
            </form>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
