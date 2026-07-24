"use client";

import { useEffect, useState } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS, dashboardLoginUrl } from "../lib/api";
import { getSession, clearSession } from "../lib/session";

export default function DashboardClient() {
  const [session, setSessionState] = useState(undefined);
  const [guilds, setGuilds] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token) return;
    fetch(`${API_BASE}/dashboard/guilds`, {
      headers: { ...API_FETCH_OPTIONS.headers, Authorization: `Bearer ${session.token}` },
    })
      .then((r) => {
        if (r.status === 401) {
          clearSession();
          setSessionState(null);
          throw new Error("Your session expired. Sign in again.");
        }
        if (!r.ok) throw new Error("Failed to load servers.");
        return r.json();
      })
      .then(setGuilds)
      .catch((e) => setError(e.message));
  }, [session]);

  function signOut() {
    clearSession();
    setSessionState(null);
    setGuilds(null);
  }

  return (
    <>
      <Navbar active="dashboard" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl mx-auto">
            <p className="eyebrow">Dashboard</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Server config</h1>
            <p className="text-zinc-400 mb-10">Sign in with Discord to toggle commands per server.</p>

            {session === undefined && <p className="text-sm text-zinc-400">Loading...</p>}

            {session === null && (
              <a href={dashboardLoginUrl()} className="btn-primary px-6 py-3 rounded-md font-medium inline-block">
                Sign in with Discord
              </a>
            )}

            {session?.token && (
              <>
                <div className="flex items-center justify-between gap-4 mb-6">
                  <p className="text-sm text-zinc-400 min-w-0 truncate">
                    Signed in as <span className="text-white">{session.user?.username}</span>
                  </p>
                  <button
                    onClick={signOut}
                    className="text-sm text-zinc-400 hover:text-white transition-colors shrink-0"
                  >
                    Sign out
                  </button>
                </div>

                {error && <p className="text-sm text-red-400">{error}</p>}
                {guilds === null && !error && <p className="text-sm text-zinc-400">Loading servers...</p>}
                {guilds?.length === 0 && (
                  <p className="text-sm text-zinc-400">
                    No servers found where you're an administrator and Tether is present.
                  </p>
                )}

                <div className="grid sm:grid-cols-2 gap-4">
                  {guilds?.map((guild) => (
                    <a
                      key={guild.id}
                      href={`/dashboard/guild?id=${guild.id}`}
                      className="surface rounded-xl p-5 flex items-center gap-3 min-w-0"
                    >
                      {guild.icon_url ? (
                        <img src={guild.icon_url} alt="" className="w-10 h-10 rounded-full object-cover shrink-0" />
                      ) : (
                        <div className="w-10 h-10 rounded-full bg-zinc-800 shrink-0" />
                      )}
                      <span className="text-sm font-medium text-white truncate min-w-0">{guild.name}</span>
                    </a>
                  ))}
                </div>
              </>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
