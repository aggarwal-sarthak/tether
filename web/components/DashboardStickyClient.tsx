"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { Pin, Plus } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Switch from "./Switch";
import Select from "./Select";
import EmptyState from "./EmptyState";
import ConfirmButton from "./ConfirmButton";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { StickyConfigResponse, StickyEntry } from "../lib/types";

const MAX_LEN = 2000;

export default function DashboardStickyClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, data, setData, error, setError, postConfig } = useGuildConfig<StickyConfigResponse>(
    guildId,
    "sticky-config",
    "Couldn't load this server's sticky messages."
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
      toast(`Sticky ${sticky.is_active ? "paused" : "resumed"} in #${sticky.channel_name ?? "channel"}.`);
    } catch (e) {
      toast((e as Error).message, "error");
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
      setDrafts((prev) => {
        const next = { ...prev };
        delete next[sticky.channel_id];
        return next;
      });
      toast(`Sticky updated in #${sticky.channel_name ?? "channel"}.`);
    } catch (e) {
      toast((e as Error).message, "error");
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
      if (channel) toast(`Sticky moved to #${channel.name}.`);
    } catch (e) {
      toast((e as Error).message, "error");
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
      toast("Sticky message deleted.");
    } catch (e) {
      toast((e as Error).message, "error");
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
                {
                  channel_id: newChannel,
                  channel_name: channel?.name ?? null,
                  content: newContent.trim(),
                  is_active: true,
                },
              ],
            }
          : prev
      );
      setNewChannel("");
      setNewContent("");
      if (channel) toast(`Sticky created in #${channel.name}.`);
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  const usedIds = new Set(data?.stickies?.map((s) => s.channel_id) ?? []);
  const availableChannels = data?.channels?.filter((c) => !usedIds.has(c.id)) ?? [];
  const atCap = !!data && data.stickies.length >= data.max;

  return (
    <DashboardConfigPage
      title="Sticky messages"
      description="A message Tether keeps re-posting at the bottom of a channel so it never scrolls away."
      active="sticky"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      meta={
        data ? (
          <span className={`tabular-nums ${atCap ? "badge-warn" : "badge-neutral"}`}>
            {data.stickies.length} of {data.max}
          </span>
        ) : null
      }
    >
      {data && (
        <div className="space-y-4">
          {data.stickies.length === 0 && (
            <EmptyState
              icon={Pin}
              title="No sticky messages"
              message="Pin rules, a FAQ, or a welcome note to the bottom of a busy channel."
            />
          )}

          {data.stickies.map((sticky) => {
            const draft = drafts[sticky.channel_id];
            const dirty = draft != null && draft.trim() !== sticky.content;
            const value = draft ?? sticky.content;
            return (
              <div key={sticky.channel_id} className="card overflow-hidden">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-3 py-2.5">
                  <label className="sr-only" htmlFor={`sticky-ch-${sticky.channel_id}`}>
                    Channel for this sticky
                  </label>
                  <Select
                    id={`sticky-ch-${sticky.channel_id}`}
                    value={sticky.channel_id}
                    disabled={pending === sticky.channel_id}
                    onChange={(e) => move(sticky, e.target.value)}
                    className="min-w-0 flex-1 sm:max-w-xs"
                  >
                    <option value={sticky.channel_id}>#{sticky.channel_name ?? sticky.channel_id}</option>
                    {availableChannels.map((c) => (
                      <option key={c.id} value={c.id}>
                        #{c.name}
                      </option>
                    ))}
                  </Select>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className={sticky.is_active ? "badge-ok" : "badge-neutral"}>
                      {sticky.is_active ? "Posting" : "Paused"}
                    </span>
                    <Switch
                      checked={sticky.is_active}
                      busy={pending === sticky.channel_id}
                      onChange={() => toggle(sticky)}
                      label={`Toggle sticky in ${sticky.channel_name ?? "channel"}`}
                    />
                    <ConfirmButton
                      label={`Delete sticky in ${sticky.channel_name ?? "channel"}`}
                      idleText="Delete"
                      disabled={pending === sticky.channel_id}
                      onConfirm={() => remove(sticky)}
                    />
                  </div>
                </div>

                <div className="p-3">
                  <label className="sr-only" htmlFor={`sticky-body-${sticky.channel_id}`}>
                    Message content
                  </label>
                  <textarea
                    id={`sticky-body-${sticky.channel_id}`}
                    value={value}
                    maxLength={MAX_LEN}
                    onChange={(e) => setDrafts((prev) => ({ ...prev, [sticky.channel_id]: e.target.value }))}
                    rows={4}
                    className="field resize-y leading-relaxed"
                  />
                  <div className="mt-2 flex items-center justify-between gap-3">
                    <span className="text-xs tabular-nums text-ink-3">
                      {value.length}/{MAX_LEN}
                    </span>
                    {/* The save control only exists once there's something to save. */}
                    {dirty && (
                      <div className="flex gap-2">
                        <button
                          onClick={() =>
                            setDrafts((prev) => {
                              const next = { ...prev };
                              delete next[sticky.channel_id];
                              return next;
                            })
                          }
                          className="btn-ghost btn-sm"
                        >
                          Discard
                        </button>
                        <button
                          onClick={() => saveContent(sticky)}
                          disabled={pending === sticky.channel_id || !draft.trim()}
                          className="btn-primary btn-sm"
                        >
                          Save changes
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}

          {atCap ? (
            <p className="rounded-lg border border-line bg-surface-1 px-4 py-3 text-sm text-ink-2">
              You&apos;ve reached the maximum of {data.max} sticky channels. Delete one to add another.
            </p>
          ) : (
            <form onSubmit={createSticky} className="card p-4">
              <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">New sticky</p>
              <label htmlFor="sticky-new-ch" className="label">Channel</label>
              <Select id="sticky-new-ch" value={newChannel} onChange={(e) => setNewChannel(e.target.value)}>
                <option value="">Select a channel...</option>
                {availableChannels.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.name}
                  </option>
                ))}
              </Select>

              <label htmlFor="sticky-new-body" className="label mt-3">Message</label>
              <textarea
                id="sticky-new-body"
                value={newContent}
                onChange={(e) => setNewContent(e.target.value)}
                placeholder="Read the rules in #welcome before posting."
                maxLength={MAX_LEN}
                rows={4}
                className="field resize-y leading-relaxed"
              />
              <div className="mt-2 flex items-center justify-between gap-3">
                <span className="text-xs tabular-nums text-ink-3">
                  {newContent.length}/{MAX_LEN}
                </span>
                <button
                  type="submit"
                  disabled={pending === "new" || !newChannel || !newContent.trim()}
                  className="btn-primary btn-md"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  Create sticky
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
