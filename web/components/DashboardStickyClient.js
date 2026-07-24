"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import Switch from "./Switch";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { getSession } from "../lib/session";

function authHeaders(session, extra) {
  return { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}`, ...extra };
}

export default function DashboardStickyClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);
  const [drafts, setDrafts] = useState({});
  const [newChannel, setNewChannel] = useState("");
  const [newContent, setNewContent] = useState("");

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/sticky-config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load sticky messages."))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function post(body) {
    const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/sticky-config`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error((await res.text()) || "That didn't work.");
  }

  async function toggle(sticky) {
    setPending(sticky.channel_id);
    setError(null);
    try {
      await post({ action: "toggle", channel_id: sticky.channel_id, active: !sticky.is_active });
      setData((prev) => ({
        ...prev,
        stickies: prev.stickies.map((s) => (s.channel_id === sticky.channel_id ? { ...s, is_active: !s.is_active } : s)),
      }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function saveContent(sticky) {
    const content = drafts[sticky.channel_id];
    if (content == null || content.trim() === sticky.content) return;
    setPending(sticky.channel_id);
    setError(null);
    try {
      await post({ action: "set", channel_id: sticky.channel_id, content: content.trim() });
      setData((prev) => ({
        ...prev,
        stickies: prev.stickies.map((s) => (s.channel_id === sticky.channel_id ? { ...s, content: content.trim() } : s)),
      }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function remove(sticky) {
    setPending(sticky.channel_id);
    setError(null);
    try {
      await post({ action: "remove", channel_id: sticky.channel_id });
      setData((prev) => ({ ...prev, stickies: prev.stickies.filter((s) => s.channel_id !== sticky.channel_id) }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function createSticky(e) {
    e.preventDefault();
    if (!newChannel || !newContent.trim()) return;
    setPending("new");
    setError(null);
    try {
      await post({ action: "set", channel_id: newChannel, content: newContent.trim() });
      const channel = data.channels.find((c) => c.id === newChannel);
      setData((prev) => ({
        ...prev,
        stickies: [
          ...prev.stickies,
          { channel_id: newChannel, channel_name: channel?.name, content: newContent.trim(), is_active: true },
        ],
      }));
      setNewChannel("");
      setNewContent("");
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  const usedChannelIds = new Set(data?.stickies?.map((s) => s.channel_id) ?? []);
  const availableChannels = data?.channels?.filter((c) => !usedChannelIds.has(c.id)) ?? [];
  const atCap = data && data.stickies.length >= data.max;

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mx-auto">
            <a
              href={`/dashboard/guild?id=${guildId}`}
              className="text-sm text-zinc-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6"
            >
              &larr; Back to server config
            </a>
            <p className="eyebrow">Dashboard</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Sticky messages</h1>
            <p className="text-zinc-400 mb-10">
              A repeating message re-sent to the bottom of a channel. Up to {data?.max ?? 5} per server.
            </p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !data && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {data && (
              <div className="space-y-4">
                {data.stickies.map((sticky) => (
                  <div key={sticky.channel_id} className="surface rounded-xl p-4">
                    <div className="flex items-center justify-between gap-4 mb-3">
                      <span className="text-sm font-medium text-white truncate min-w-0">
                        #{sticky.channel_name ?? sticky.channel_id}
                      </span>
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
                      rows={2}
                      className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600 transition-colors resize-none"
                    />
                    {drafts[sticky.channel_id] != null && drafts[sticky.channel_id].trim() !== sticky.content && (
                      <button
                        onClick={() => saveContent(sticky)}
                        disabled={pending === sticky.channel_id || !drafts[sticky.channel_id].trim()}
                        className="btn-secondary px-4 py-1.5 rounded-md text-xs font-medium mt-2 disabled:opacity-50"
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
                      className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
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
                      rows={2}
                      className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600 resize-none"
                    />
                    <button
                      type="submit"
                      disabled={pending === "new" || !newChannel || !newContent.trim()}
                      className="btn-primary px-5 py-2 rounded-md font-medium text-sm disabled:opacity-50"
                    >
                      Create
                    </button>
                  </form>
                )}
              </div>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
