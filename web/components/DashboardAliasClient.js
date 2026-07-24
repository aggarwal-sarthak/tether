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

export default function DashboardAliasClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [aliases, setAliases] = useState(null);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/alias-config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load aliases."))))
      .then((d) => setAliases(d.aliases))
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function addAlias(e) {
    e.preventDefault();
    const trimmedName = name.trim().toLowerCase();
    if (!trimmedName || !target.trim()) return;
    setPending("add");
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/alias-config`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ name: trimmedName, target }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't add that alias.");
      setAliases((prev) =>
        [...prev.filter((a) => a.name !== trimmedName), { name: trimmedName, target: target.trim() }].sort((a, b) =>
          a.name.localeCompare(b.name)
        )
      );
      setName("");
      setTarget("");
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function removeAlias(aliasName) {
    setPending(aliasName);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/alias-config`, {
        method: "POST",
        headers: authHeaders(session, { "Content-Type": "application/json" }),
        body: JSON.stringify({ name: aliasName, target: null }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't remove that alias.");
      setAliases((prev) => prev.filter((a) => a.name !== aliasName));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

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
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Aliases</h1>
            <p className="text-zinc-400 mb-10">
              Create shortcuts to existing commands, e.g. <code className="text-brand">bl</code> &rarr;{" "}
              <code className="text-brand">ban --silent</code>.
            </p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !aliases && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {aliases && (
              <>
                <form onSubmit={addAlias} className="flex flex-col sm:flex-row gap-2 mb-8">
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="alias name"
                    maxLength={32}
                    spellCheck={false}
                    className="sm:w-40 bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2.5 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
                  />
                  <input
                    type="text"
                    value={target}
                    onChange={(e) => setTarget(e.target.value)}
                    placeholder="target command, e.g. ban --silent"
                    maxLength={200}
                    spellCheck={false}
                    className="flex-1 min-w-0 bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2.5 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
                  />
                  <button
                    type="submit"
                    disabled={pending === "add" || !name.trim() || !target.trim()}
                    className="btn-primary px-5 rounded-md font-medium text-sm shrink-0 disabled:opacity-50"
                  >
                    Add
                  </button>
                </form>

                {aliases.length === 0 ? (
                  <p className="text-sm text-zinc-400">No aliases configured yet.</p>
                ) : (
                  <div className="space-y-2">
                    {aliases.map((a) => (
                      <div key={a.name} className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4">
                        <div className="min-w-0 flex items-baseline gap-2">
                          <code className="text-sm text-brand font-mono shrink-0">{a.name}</code>
                          <span className="text-zinc-600 shrink-0">&rarr;</span>
                          <code className="text-sm text-zinc-300 font-mono truncate min-w-0 flex-1">{a.target}</code>
                        </div>
                        <button
                          onClick={() => removeAlias(a.name)}
                          disabled={pending === a.name}
                          className="text-xs text-red-400 hover:underline shrink-0 disabled:opacity-50"
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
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
