"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { getSession } from "../lib/session";

function authHeaders(session, extra) {
  return { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}`, ...extra };
}

export default function DashboardSlowmodeClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);
  const [newChannel, setNewChannel] = useState("");

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/slowmode-config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load adaptive slowmode config."))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function post(body) {
    const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/slowmode-config`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error((await res.text()) || "That didn't work.");
  }

  async function remove(channel) {
    setPending(channel.id);
    setError(null);
    try {
      await post({ channel_id: channel.id, enabled: false });
      setData((prev) => ({
        ...prev,
        channels: prev.channels.filter((c) => c.id !== channel.id),
        available_channels: [...prev.available_channels, channel].sort((a, b) => a.name.localeCompare(b.name)),
      }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function add(e) {
    e.preventDefault();
    if (!newChannel) return;
    setPending("add");
    setError(null);
    try {
      await post({ channel_id: newChannel, enabled: true });
      const channel = data.available_channels.find((c) => c.id === newChannel);
      setData((prev) => ({
        ...prev,
        channels: [...prev.channels, channel],
        available_channels: prev.available_channels.filter((c) => c.id !== newChannel),
      }));
      setNewChannel("");
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  const atCap = data && data.channels.length >= data.max;

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-lg mx-auto">
            <a
              href={`/dashboard/guild?id=${guildId}`}
              className="text-sm text-zinc-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6"
            >
              &larr; Back to server config
            </a>
            <p className="eyebrow">Dashboard</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Adaptive slowmode</h1>
            <p className="text-zinc-400 mb-10">
              Automatically raises and lowers slowmode based on chat activity. Up to {data?.max ?? 5} channels.
            </p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !data && !error && <p className="text-sm text-zinc-400">Loading...</p>}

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
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
