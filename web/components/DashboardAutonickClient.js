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

const TRIGGER_LABELS = { join: "Member Join", role_add: "Role Added", role_remove: "Role Removed" };
const TARGET_LABELS = { user: "Users", bot: "Bots", all: "Everyone" };

export default function DashboardAutonickClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const [session, setSessionState] = useState(undefined);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [pending, setPending] = useState(null);

  const [target, setTarget] = useState("user");
  const [trigger, setTrigger] = useState("join");
  const [roleId, setRoleId] = useState("");
  const [prefix, setPrefix] = useState("");
  const [suffix, setSuffix] = useState("");

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    fetch(`${API_BASE}/dashboard/guilds/${guildId}/autonick-config`, { headers: authHeaders(session) })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load autonick rules."))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session, guildId]);

  async function post(body) {
    const res = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/autonick-config`, {
      method: "POST",
      headers: authHeaders(session, { "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error((await res.text()) || "That didn't work.");
  }

  async function toggle(rule) {
    setPending(rule.id);
    setError(null);
    try {
      await post({ action: "toggle", id: rule.id });
      setData((prev) => ({
        ...prev,
        rules: prev.rules.map((r) => (r.id === rule.id ? { ...r, enabled: !r.enabled } : r)),
      }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  async function remove(rule) {
    setPending(rule.id);
    setError(null);
    try {
      await post({ action: "remove", id: rule.id });
      setData((prev) => ({ ...prev, rules: prev.rules.filter((r) => r.id !== rule.id) }));
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  const needsRole = trigger === "role_add" || trigger === "role_remove";

  async function createRule(e) {
    e.preventDefault();
    if (needsRole && !roleId) {
      setError("Select a role for this trigger.");
      return;
    }
    setPending("create");
    setError(null);
    try {
      await post({
        action: "create",
        target,
        trigger,
        role_id: needsRole ? roleId : null,
        prefix: prefix || null,
        suffix: suffix || null,
      });
      const refreshed = await fetch(`${API_BASE}/dashboard/guilds/${guildId}/autonick-config`, {
        headers: authHeaders(session),
      }).then((r) => r.json());
      setData(refreshed);
      setPrefix("");
      setSuffix("");
      setRoleId("");
    } catch (e) {
      setError(e.message);
    } finally {
      setPending(null);
    }
  }

  const atCap = data && data.rules.length >= data.max;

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
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Autonick</h1>
            <p className="text-zinc-400 mb-10">
              Automatically add a prefix or suffix to nicknames on join or role change. Up to {data?.max ?? 5} rules.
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
                {data.rules.map((rule) => (
                  <div key={rule.id} className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4">
                    <div className="min-w-0">
                      <p className="text-sm text-white truncate">
                        {TARGET_LABELS[rule.target] ?? rule.target} &middot; {TRIGGER_LABELS[rule.trigger] ?? rule.trigger}
                        {rule.role_name && (
                          <>
                            {" "}
                            &middot; <span className="text-zinc-400">{rule.role_name}</span>
                          </>
                        )}
                      </p>
                      <p className="text-xs text-zinc-400 font-mono truncate">
                        {rule.prefix ?? ""}Username{rule.suffix ?? ""}
                      </p>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <Switch
                        checked={rule.enabled}
                        disabled={pending === rule.id}
                        onChange={() => toggle(rule)}
                        label={`Toggle rule ${rule.id}`}
                      />
                      <button
                        onClick={() => remove(rule)}
                        disabled={pending === rule.id}
                        className="text-xs text-red-400 hover:underline disabled:opacity-50"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                ))}
                {data.rules.length === 0 && <p className="text-sm text-zinc-400">No autonick rules yet.</p>}

                {atCap ? (
                  <p className="text-sm text-zinc-500 pt-2">
                    Maximum of {data.max} rules reached. Remove one to add another.
                  </p>
                ) : (
                  <form onSubmit={createRule} className="surface rounded-xl p-4 space-y-3">
                    <p className="text-xs text-zinc-400 uppercase tracking-wide">Add a rule</p>
                    <div className="grid sm:grid-cols-2 gap-3">
                      <select
                        value={target}
                        onChange={(e) => setTarget(e.target.value)}
                        className="bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                      >
                        <option value="user">Users</option>
                        <option value="bot">Bots</option>
                        <option value="all">Everyone</option>
                      </select>
                      <select
                        value={trigger}
                        onChange={(e) => {
                          setTrigger(e.target.value);
                          setRoleId("");
                        }}
                        className="bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                      >
                        <option value="join">On member join</option>
                        <option value="role_add">On role added</option>
                        <option value="role_remove">On role removed</option>
                      </select>
                    </div>
                    {needsRole && (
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
                    )}
                    <div className="grid sm:grid-cols-2 gap-3">
                      <input
                        type="text"
                        value={prefix}
                        onChange={(e) => setPrefix(e.target.value)}
                        placeholder="Prefix (optional)"
                        maxLength={16}
                        className="bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                      />
                      <input
                        type="text"
                        value={suffix}
                        onChange={(e) => setSuffix(e.target.value)}
                        placeholder="Suffix (optional)"
                        maxLength={16}
                        className="bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2 text-sm focus:outline-none focus:border-zinc-600"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={pending === "create" || (needsRole && !roleId)}
                      className="btn-primary px-5 py-2 rounded-md font-medium text-sm disabled:opacity-50"
                    >
                      Create rule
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
