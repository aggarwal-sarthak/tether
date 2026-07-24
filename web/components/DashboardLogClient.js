"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { getSession } from "../lib/session";

export default function DashboardLogClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/log-config`, {
      headers: { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}` },
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load logging config."))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function setChannel(type, channelId) {
    setPending(type);
    try {
      const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/log-config`, {
        method: "POST",
        headers: {
          ...API_FETCH_OPTIONS.headers,
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ type, channel_id: channelId || null }),
      });
      if (!res.ok) throw new Error();
      setData((prev) => ({
        ...prev,
        categories: prev.categories.map((cat) => ({
          ...cat,
          types: cat.types.map((t) => (t.type === type ? { ...t, channel_id: channelId || null } : t)),
        })),
      }));
    } catch {
      setError("Couldn't update that event. Try again.");
    } finally {
      setPending(null);
    }
  }

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl mx-auto">
            <a
              href={`/dashboard/guild?id=${guildId}`}
              className="text-sm text-zinc-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6"
            >
              &larr; Back to server config
            </a>
            <p className="eyebrow">Dashboard</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Logging</h1>
            <p className="text-zinc-400 mb-10">
              Pick a channel for each event. Leave one as &ldquo;Not set&rdquo; to skip logging it.
            </p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !data && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {data && (
              <div className="space-y-8">
                {data.categories.map((cat) => (
                  <div key={cat.name}>
                    <div className="flex items-center gap-2 mb-3">
                      <span className="text-sm font-medium text-zinc-300">{cat.name}</span>
                      <div className="h-px flex-1 bg-zinc-900 ml-2" />
                    </div>
                    <div className="space-y-2">
                      {cat.types.map((t) => (
                        <div
                          key={t.type}
                          className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4"
                        >
                          <span className="text-sm text-white truncate min-w-0 flex-1">{t.label}</span>
                          <select
                            value={t.channel_id ?? ""}
                            disabled={pending === t.type}
                            onChange={(e) => setChannel(t.type, e.target.value)}
                            className="bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-1.5 text-sm focus:outline-none focus:border-zinc-600 disabled:opacity-50 shrink-0 max-w-[180px]"
                          >
                            <option value="">Not set</option>
                            {data.channels.map((c) => (
                              <option key={c.id} value={c.id}>
                                #{c.name}
                              </option>
                            ))}
                          </select>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
