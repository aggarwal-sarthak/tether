"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Switch from "./Switch";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { StickyConfigResponse, StickyEntry } from "../lib/types";

export default function DashboardStickyClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, data, setData, error, setError, postConfig } = useGuildConfig<StickyConfigResponse>(
    guildId,
    "sticky-config",
    "Failed to load sticky messages."
  );
  const [pending, setPending] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [newChannel, setNewChannel] = useState("");
  const [newContent, setNewContent] = useState("");

  async function toggle(sticky: StickyEntry) {
    setPending(sticky.channel_id);
    setError(null);
    try {
      await postConfig({ action: "toggle", channel_id: sticky.channel_id, active: !sticky.is_active });
      setData((prev) =>
        prev
          ? {
              ...prev,
              stickies: prev.stickies.map((s) =>
                s.channel_id === sticky.channel_id ? { ...s, is_active: !s.is_active } : s
              ),
            }
          : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function saveContent(sticky: StickyEntry) {
    const content = drafts[sticky.channel_id];
    if (content == null || content.trim() === sticky.content) return;
    setPending(sticky.channel_id);
    setError(null);
    try {
      await postConfig({ action: "set", channel_id: sticky.channel_id, content: content.trim() });
      setData((prev) =>
        prev
          ? {
              ...prev,
              stickies: prev.stickies.map((s) =>
                s.channel_id === sticky.channel_id ? { ...s, content: content.trim() } : s
              ),
            }
          : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function move(sticky: StickyEntry, newChannelId: string) {
    if (!newChannelId || newChannelId === sticky.channel_id) return;
    setPending(sticky.channel_id);
    setError(null);
    try {
      await postConfig({ action: "move", channel_id: sticky.channel_id, new_channel_id: newChannelId });
      const channel = data?.channels.find((c) => c.id === newChannelId);
      setData((prev) =>
        prev
          ? {
              ...prev,
              stickies: prev.stickies.map((s) =>
                s.channel_id === sticky.channel_id
                  ? { ...s, channel_id: newChannelId, channel_name: channel?.name ?? null }
                  : s
              ),
            }
          : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function remove(sticky: StickyEntry) {
    setPending(sticky.channel_id);
    setError(null);
    try {
      await postConfig({ action: "remove", channel_id: sticky.channel_id });
      setData((prev) =>
        prev ? { ...prev, stickies: prev.stickies.filter((s) => s.channel_id !== sticky.channel_id) } : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function createSticky(e: FormEvent) {
    e.preventDefault();
    if (!newChannel || !newContent.trim()) return;
    setPending("new");
    setError(null);
    try {
      await postConfig({ action: "set", channel_id: newChannel, content: newContent.trim() });
      const channel = data?.channels.find((c) => c.id === newChannel);
      setData((prev) =>
        prev
          ? {
              ...prev,
              stickies: [
                ...prev.stickies,
                { channel_id: newChannel, channel_name: channel?.name ?? null, content: newContent.trim(), is_active: true },
              ],
            }
          : prev
      );
      setNewChannel("");
      setNewContent("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  const usedChannelIds = new Set(data?.stickies?.map((s) => s.channel_id) ?? []);
  const availableChannels = data?.channels?.filter((c) => !usedChannelIds.has(c.id)) ?? [];
  const atCap = !!data && data.stickies.length >= data.max;

  return (
    <DashboardConfigPage
      title="Sticky messages"
      description={`A repeating message re-sent to the bottom of a channel. Up to ${data?.max ?? 5} per server.`}
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
    >
      {data && (
        <div className="space-y-4">
          {data.stickies.map((sticky) => (
            <div key={sticky.channel_id} className="surface rounded-xl p-4">
              <div className="flex items-center justify-between gap-4 mb-3">
                <select
                  value={sticky.channel_id}
                  disabled={pending === sticky.channel_id}
                  onChange={(e) => move(sticky, e.target.value)}
                  aria-label={`Channel for sticky (currently #${sticky.channel_name ?? sticky.channel_id})`}
                  className="min-w-0 flex-1 bg-zinc-950 text-sm font-medium text-white truncate rounded-md px-2 py-1 -mx-2 focus:outline-none disabled:opacity-50 [color-scheme:dark]"
                >
                  <option value={sticky.channel_id}>#{sticky.channel_name ?? sticky.channel_id}</option>
                  {availableChannels.map((c) => (
                    <option key={c.id} value={c.id}>
                      #{c.name}
                    </option>
                  ))}
                </select>
                <div className="flex items-center gap-3 shrink-0">
                  <Switch
                    checked={sticky.is_active}
                    disabled={pending === sticky.channel_id}
                    onChange={() => toggle(sticky)}
                    label={`Toggle sticky in #${sticky.channel_name ?? sticky.channel_id}`}
                  />
                  <button
                    onClick={() => remove(sticky)}
                    disabled={pending === sticky.channel_id}
                    className="text-xs text-red-400 hover:underline disabled:opacity-50"
                  >
                    Remove
                  </button>
                </div>
              </div>
              <textarea
                value={drafts[sticky.channel_id] ?? sticky.content}
                onChange={(e) => setDrafts((prev) => ({ ...prev, [sticky.channel_id]: e.target.value }))}
                rows={5}
                className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-700 transition-colors resize-y"
              />
              {drafts[sticky.channel_id] != null && drafts[sticky.channel_id].trim() !== sticky.content && (
                <button
                  onClick={() => saveContent(sticky)}
                  disabled={pending === sticky.channel_id || !drafts[sticky.channel_id].trim()}
                  className="btn-secondary px-4 py-1.5 text-xs font-medium mt-2 disabled:opacity-50"
                >
                  Save changes
                </button>
              )}
            </div>
          ))}

          {data.stickies.length === 0 && <p className="text-sm text-zinc-400">No sticky messages yet.</p>}

          {atCap ? (
            <p className="text-sm text-zinc-500 pt-2">
              Maximum of {data.max} sticky channels reached. Remove one to add another.
            </p>
          ) : (
            <form onSubmit={createSticky} className="surface rounded-xl p-4 space-y-3">
              <p className="text-xs text-zinc-400 uppercase tracking-wide">Add to a channel</p>
              <select
                value={newChannel}
                onChange={(e) => setNewChannel(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-700"
              >
                <option value="">Select a channel...</option>
                {availableChannels.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.name}
                  </option>
                ))}
              </select>
              <textarea
                value={newContent}
                onChange={(e) => setNewContent(e.target.value)}
                placeholder="Message content"
                rows={5}
                className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-700 resize-y"
              />
              <button
                type="submit"
                disabled={pending === "new" || !newChannel || !newContent.trim()}
                className="btn-primary px-5 py-2 font-medium text-sm disabled:opacity-50"
              >
                Create
              </button>
            </form>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
