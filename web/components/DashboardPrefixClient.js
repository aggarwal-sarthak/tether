"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { getSession } from "../lib/session";

export default function DashboardPrefixClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [input, setInput] = useState("");
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/prefix-config`, {
      headers: { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}` },
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load prefix config."))))
      .then((d) => {
        setData(d);
        setInput(d.prefix ?? "");
      })
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function save(prefix) {
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/prefix-config`, {
        method: "POST",
        headers: {
          ...API_FETCH_OPTIONS.headers,
          "Content-Type": "application/json",
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ prefix }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't update the prefix.");
      setData((prev) => ({ ...prev, prefix }));
      setInput(prefix ?? "");
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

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
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Prefix</h1>
            <p className="text-zinc-400 mb-10">Set a custom prefix for text commands. Slash commands aren&apos;t affected.</p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !data && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {data && (
              <>
                <p className="text-xs text-zinc-400 uppercase tracking-wide mb-2">Current prefix</p>
                <p className="text-2xl font-mono text-white mb-6">
                  {data.prefix ?? data.default_prefix}
                  {!data.prefix && <span className="text-xs text-zinc-500 ml-2 align-middle">(default)</span>}
                </p>

                <label htmlFor="prefix-input" className="sr-only">New prefix</label>
                <div className="flex gap-2">
                  <input
                    id="prefix-input"
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={data.default_prefix}
                    maxLength={10}
                    spellCheck={false}
                    className="flex-1 min-w-0 bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
                  />
                  <button
                    onClick={() => save(input)}
                    disabled={saving || !input.trim()}
                    className="btn-primary px-5 rounded-md font-medium text-sm shrink-0 disabled:opacity-50"
                  >
                    Save
                  </button>
                </div>
                {data.prefix && (
                  <button
                    onClick={() => save(null)}
                    disabled={saving}
                    className="text-xs text-zinc-400 hover:text-white transition-colors mt-4 disabled:opacity-50"
                  >
                    Reset to default ({data.default_prefix})
                  </button>
                )}
              </>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
