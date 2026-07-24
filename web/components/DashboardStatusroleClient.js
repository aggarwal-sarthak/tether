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

export default function DashboardStatusroleClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  const [roleId, setRoleId] = useState("");
  const [conditionType, setConditionType] = useState("invite");
  const [conditionValue, setConditionValue] = useState("");
  const [logChannelId, setLogChannelId] = useState("");

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/statusrole-config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load status role config."))))
      .then((d) => {
        setData(d);
        if (d.config) {
          setRoleId(d.config.role_id ?? "");
          setConditionType(d.config.condition_type ?? "invite");
          setConditionValue(d.config.condition_value ?? "");
          setLogChannelId(d.config.log_channel_id ?? "");
        }
      })
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function post(body) {
    const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/statusrole-config`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error((await res.text()) || "That didn't work.");
  }

  async function save(e) {
    e.preventDefault();
    if (!roleId) {
      setError("Select a role.");
      return;
    }
    if (conditionType === "text" && !conditionValue.trim()) {
      setError("Enter text to match, or switch to invite link mode.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await post({
        action: "save",
        role_id: roleId,
        condition_type: conditionType,
        condition_value: conditionType === "text" ? conditionValue.trim() : null,
        log_channel_id: logChannelId || null,
      });
      const refreshed = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/statusrole-config`, {
        headers: authHeaders(session),
      }).then((r) => r.json());
      setData(refreshed);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function disableRole() {
    setSaving(true);
    setError(null);
    try {
      await post({ action: "disable" });
      setData((prev) => ({ ...prev, config: prev.config ? { ...prev.config, enabled: false } : null }));
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  async function resetRole() {
    setSaving(true);
    setError(null);
    try {
      await post({ action: "reset" });
      setData((prev) => ({ ...prev, config: null }));
      setRoleId("");
      setConditionType("invite");
      setConditionValue("");
      setLogChannelId("");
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
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Status role</h1>
            <p className="text-zinc-400 mb-10">Auto-assign a role when a member&apos;s custom status matches a condition.</p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && !data && !error && <p className="text-sm text-zinc-400">Loading...</p>}

            {data && (
              <>
                {data.config && (
                  <p className="text-sm mb-6">
                    Currently{" "}
                    <span className={data.config.enabled ? "text-emerald-400" : "text-zinc-500"}>
                      {data.config.enabled ? "enabled" : "disabled"}
                    </span>
                    {data.config.role_name && (
                      <>
                        {" "}
                        for <span className="text-white">{data.config.role_name}</span>
                      </>
                    )}
                  </p>
                )}

                <form onSubmit={save} className="space-y-4">
                  <div>
                    <label className="text-xs text-zinc-400 uppercase tracking-wide mb-2 block">Role to assign</label>
                    <select
                      value={roleId}
                      onChange={(e) => setRoleId(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                    >
                      <option value="">Select a role...</option>
                      {data.roles.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="text-xs text-zinc-400 uppercase tracking-wide mb-2 block">Condition</label>
                    <div className="flex gap-2 mb-2">
                      <button
                        type="button"
                        onClick={() => setConditionType("invite")}
                        className={`flex-1 text-sm px-3 py-2 rounded-md border transition-colors ${
                          conditionType === "invite" ? "border-brand text-white bg-zinc-900" : "border-zinc-800 text-zinc-400"
                        }`}
                      >
                        Server invite link
                      </button>
                      <button
                        type="button"
                        onClick={() => setConditionType("text")}
                        className={`flex-1 text-sm px-3 py-2 rounded-md border transition-colors ${
                          conditionType === "text" ? "border-brand text-white bg-zinc-900" : "border-zinc-800 text-zinc-400"
                        }`}
                      >
                        Custom text
                      </button>
                    </div>
                    {conditionType === "text" && (
                      <input
                        type="text"
                        value={conditionValue}
                        onChange={(e) => setConditionValue(e.target.value)}
                        placeholder="Text to match, e.g. discord.gg/myguild"
                        maxLength={200}
                        className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                      />
                    )}
                  </div>

                  <div>
                    <label className="text-xs text-zinc-400 uppercase tracking-wide mb-2 block">Log channel (optional)</label>
                    <select
                      value={logChannelId}
                      onChange={(e) => setLogChannelId(e.target.value)}
                      className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                    >
                      <option value="">None</option>
                      {data.channels.map((c) => (
                        <option key={c.id} value={c.id}>
                          #{c.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex flex-wrap gap-3">
                    <button type="submit" disabled={saving} className="btn-primary px-5 py-2 rounded-md font-medium text-sm disabled:opacity-50">
                      Save
                    </button>
                    {data.config && (
                      <>
                        <button
                          type="button"
                          onClick={disableRole}
                          disabled={saving || !data.config.enabled}
                          className="btn-secondary px-5 py-2 rounded-md font-medium text-sm disabled:opacity-50"
                        >
                          Disable
                        </button>
                        <button
                          type="button"
                          onClick={resetRole}
                          disabled={saving}
                          className="text-sm text-red-400 hover:underline disabled:opacity-50"
                        >
                          Delete config
                        </button>
                      </>
                    )}
                  </div>
                </form>
              </>
            )}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
