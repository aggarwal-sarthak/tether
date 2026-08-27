"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import ConfirmButton from "./ConfirmButton";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { StatusroleConfigResponse } from "../lib/types";

const CONDITIONS = [
  { value: "invite", label: "Server invite link", hint: "Matches this server's invite in a custom status" },
  { value: "text", label: "Custom text", hint: "Matches any text you specify" },
] as const;

export default function DashboardStatusroleClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError, postConfig } =
    useGuildConfig<StatusroleConfigResponse>(guildId, "statusrole-config", "Couldn't load the status role settings.");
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
      toast("Pick a role to assign.", "error");
      return;
    }
    if (conditionType === "text" && !conditionValue.trim()) {
      toast("Enter the text to match, or switch to invite link.", "error");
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
      toast("Status role saved.");
    } catch (e) {
      toast((e as Error).message, "error");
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
      toast("Status role disabled.");
    } catch (e) {
      toast((e as Error).message, "error");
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
      toast("Status role configuration deleted.");
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setSaving(false);
    }
  }

  const live = data?.config?.enabled;

  return (
    <DashboardConfigPage
      title="Status role"
      description="Reward members who advertise your server: when their custom status matches, Tether gives them a role."
      active="statusrole"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-xl"
      meta={
        data?.config ? <span className={live ? "badge-ok" : "badge-neutral"}>{live ? "Active" : "Paused"}</span> : null
      }
    >
      {data && (
        <form onSubmit={save} className="space-y-5">
          <div>
            <label htmlFor="sr-role" className="label">Role to assign</label>
            <Select id="sr-role" value={roleId} onChange={(e) => setRoleId(e.target.value)}>
              <option value="">Select a role...</option>
              {data.roles.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </Select>
            <p className="hint">Tether&apos;s own role must sit above this one in your role list.</p>
          </div>

          <div>
            <span className="label">Match on</span>
            {/* Radio cards rather than a select: two options, each needing a
                line of explanation to choose between them. */}
            <div className="grid gap-2 sm:grid-cols-2" role="radiogroup" aria-label="Match on">
              {CONDITIONS.map((c) => {
                const on = conditionType === c.value;
                return (
                  <button
                    key={c.value}
                    type="button"
                    role="radio"
                    aria-checked={on}
                    onClick={() => setConditionType(c.value)}
                    className={`rounded-lg border p-3 text-left transition-colors duration-fast ease-out ${
                      on
                        ? "border-brand/50 bg-brand-dim"
                        : "border-line bg-surface-1 hover:border-line-strong hover:bg-surface-2"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <span
                        className={`flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full border ${
                          on ? "border-brand" : "border-line-strong"
                        }`}
                        aria-hidden="true"
                      >
                        {on && <span className="h-1.5 w-1.5 rounded-full bg-brand" />}
                      </span>
                      <span className={`text-sm font-medium ${on ? "text-ink" : "text-ink-2"}`}>{c.label}</span>
                    </span>
                    <span className={`mt-1 block pl-[1.375rem] text-xs ${on ? "text-ink-2" : "text-ink-3"}`}>{c.hint}</span>
                  </button>
                );
              })}
            </div>

            {conditionType === "text" && (
              <div className="mt-3">
                <label htmlFor="sr-text" className="label">Text to match</label>
                <input
                  id="sr-text"
                  type="text"
                  value={conditionValue}
                  onChange={(e) => setConditionValue(e.target.value)}
                  placeholder="discord.gg/myguild"
                  maxLength={200}
                  spellCheck={false}
                  className="field font-mono"
                />
              </div>
            )}
          </div>

          <div>
            <label htmlFor="sr-log" className="label">Log channel (optional)</label>
            <Select id="sr-log" value={logChannelId} onChange={(e) => setLogChannelId(e.target.value)}>
              <option value="">Don&apos;t log</option>
              {data.channels.map((c) => (
                <option key={c.id} value={c.id}>
                  #{c.name}
                </option>
              ))}
            </Select>
          </div>

          <div className="flex flex-wrap items-center gap-2 border-t border-line-soft pt-4">
            <button type="submit" disabled={saving} className="btn-primary btn-md">
              {saving ? "Saving..." : "Save changes"}
            </button>
            {data.config && (
              <>
                <button
                  type="button"
                  onClick={disableRole}
                  disabled={saving || !data.config.enabled}
                  className="btn-secondary btn-md"
                >
                  Pause
                </button>
                <ConfirmButton
                  label="Delete status role configuration"
                  idleText="Delete config"
                  disabled={saving}
                  onConfirm={resetRole}
                  className="ml-auto"
                />
              </>
            )}
          </div>
        </form>
      )}
    </DashboardConfigPage>
  );
}
