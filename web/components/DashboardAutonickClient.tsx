"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Switch from "./Switch";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { AutonickConfigResponse, AutonickRule } from "../lib/types";

const TRIGGER_LABELS: Record<string, string> = { join: "Member Join", role_add: "Role Added", role_remove: "Role Removed" };
const TARGET_LABELS: Record<string, string> = { user: "Users", bot: "Bots", all: "Everyone" };

export default function DashboardAutonickClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError, postConfig } = useGuildConfig<AutonickConfigResponse>(
    guildId,
    "autonick-config",
    "Failed to load autonick rules."
  );
  const [pending, setPending] = useState<string | null>(null);

  const [target, setTarget] = useState("user");
  const [trigger, setTrigger] = useState("join");
  const [roleId, setRoleId] = useState("");
  const [prefix, setPrefix] = useState("");
  const [suffix, setSuffix] = useState("");

  async function toggle(rule: AutonickRule) {
    setPending(rule.id);
    setError(null);
    try {
      await postConfig({ action: "toggle", id: rule.id });
      setData((prev) =>
        prev ? { ...prev, rules: prev.rules.map((r) => (r.id === rule.id ? { ...r, enabled: !r.enabled } : r)) } : prev
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  async function remove(rule: AutonickRule) {
    setPending(rule.id);
    setError(null);
    try {
      await postConfig({ action: "remove", id: rule.id });
      setData((prev) => (prev ? { ...prev, rules: prev.rules.filter((r) => r.id !== rule.id) } : prev));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  const needsRole = trigger === "role_add" || trigger === "role_remove";

  async function createRule(e: FormEvent) {
    e.preventDefault();
    if (needsRole && !roleId) {
      setError("Select a role for this trigger.");
      return;
    }
    setPending("create");
    setError(null);
    try {
      await postConfig({
        action: "create",
        target,
        trigger,
        role_id: needsRole ? roleId : null,
        prefix: prefix || null,
        suffix: suffix || null,
      });
      const refreshed = await authedFetch(`/dashboard/guilds/${guildId}/autonick-config`).then((r) => r.json());
      setData(refreshed);
      setPrefix("");
      setSuffix("");
      setRoleId("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  const atCap = !!data && data.rules.length >= data.max;

  return (
    <DashboardConfigPage
      title="Autonick"
      description={`Automatically add a prefix or suffix to nicknames on join or role change. Up to ${data?.max ?? 5} rules.`}
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
    >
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
    </DashboardConfigPage>
  );
}
