"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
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
  const [saved, setSaved] = useState(false);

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
    setSaved(false);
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
      setSaved(true);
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
              <Select
                value={roleId}
                onChange={(e) => {
                  setRoleId(e.target.value);
                  setSaved(false);
                }}
              >
                <option value="">Select a role...</option>
                {data.roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </Select>
            </div>

            <div>
              <label className="text-xs text-zinc-400 uppercase tracking-wide mb-2 block">Condition</label>
              <div className="flex gap-2 mb-2" role="radiogroup" aria-label="Condition type">
                <button
                  type="button"
                  role="radio"
                  aria-checked={conditionType === "invite"}
                  onClick={() => {
                    setConditionType("invite");
                    setSaved(false);
                  }}
                  className={`flex-1 text-sm px-3 py-2 rounded-md border transition-colors ${
                    conditionType === "invite" ? "border-brand text-white glass" : "border-white/10 text-zinc-400"
                  }`}
                >
                  Server invite link
                </button>
                <button
                  type="button"
                  role="radio"
                  aria-checked={conditionType === "text"}
                  onClick={() => {
                    setConditionType("text");
                    setSaved(false);
                  }}
                  className={`flex-1 text-sm px-3 py-2 rounded-md border transition-colors ${
                    conditionType === "text" ? "border-brand text-white glass" : "border-white/10 text-zinc-400"
                  }`}
                >
                  Custom text
                </button>
              </div>
              {conditionType === "text" && (
                <input
                  type="text"
                  value={conditionValue}
                  onChange={(e) => {
                    setConditionValue(e.target.value);
                    setSaved(false);
                  }}
                  placeholder="Text to match, e.g. discord.gg/myguild"
                  maxLength={200}
                  className="input w-full"
                />
              )}
            </div>

            <div>
              <label className="text-xs text-zinc-400 uppercase tracking-wide mb-2 block">Log channel (optional)</label>
              <Select
                value={logChannelId}
                onChange={(e) => {
                  setLogChannelId(e.target.value);
                  setSaved(false);
                }}
              >
                <option value="">None</option>
                {data.channels.map((c) => (
                  <option key={c.id} value={c.id}>
                    #{c.name}
                  </option>
                ))}
              </Select>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <button type="submit" disabled={saving} className="btn-primary px-5 py-2 font-medium text-sm disabled:opacity-50">
                Save
              </button>
              {saved && <span className="text-xs text-emerald-400">Saved.</span>}
              {data.config && (
                <>
                  <button
                    type="button"
                    onClick={disableRole}
                    disabled={saving || !data.config.enabled}
                    className="btn-secondary px-5 py-2 font-medium text-sm disabled:opacity-50"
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
