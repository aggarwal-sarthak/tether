"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { StatusroleConfigResponse } from "../lib/types";

export default function DashboardStatusroleClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError, postConfig } = useGuildConfig<StatusroleConfigResponse>(
    guildId,
    "statusrole-config",
    "Failed to load status role config."
  );
  const [saving, setSaving] = useState(false);

  const [roleId, setRoleId] = useState("");
  const [conditionType, setConditionType] = useState<"invite" | "text">("invite");
  const [conditionValue, setConditionValue] = useState("");
  const [logChannelId, setLogChannelId] = useState("");

  useEffect(() => {
    if (data?.config) {
      setRoleId(data.config.role_id ?? "");
      setConditionType(data.config.condition_type ?? "invite");
      setConditionValue(data.config.condition_value ?? "");
      setLogChannelId(data.config.log_channel_id ?? "");
    }
  }, [data]);

  async function save(e: FormEvent) {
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
      await postConfig({
        action: "save",
        role_id: roleId,
        condition_type: conditionType,
        condition_value: conditionType === "text" ? conditionValue.trim() : null,
        log_channel_id: logChannelId || null,
      });
      const refreshed = await authedFetch(`/dashboard/guilds/${guildId}/statusrole-config`).then((r) => r.json());
      setData(refreshed);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function disableRole() {
    setSaving(true);
    setError(null);
    try {
      await postConfig({ action: "disable" });
      setData((prev) => (prev ? { ...prev, config: prev.config ? { ...prev.config, enabled: false } : null } : prev));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function resetRole() {
    setSaving(true);
    setError(null);
    try {
      await postConfig({ action: "reset" });
      setData((prev) => (prev ? { ...prev, config: null } : prev));
      setRoleId("");
      setConditionType("invite");
      setConditionValue("");
      setLogChannelId("");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <DashboardConfigPage
      title="Status role"
      description="Auto-assign a role when a member's custom status matches a condition."
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-lg"
    >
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
    </DashboardConfigPage>
  );
}
