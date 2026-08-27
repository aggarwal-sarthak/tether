"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { Plus, UserCog } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Switch from "./Switch";
import Select from "./Select";
import EmptyState from "./EmptyState";
import ConfirmButton from "./ConfirmButton";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { AutonickConfigResponse, AutonickRule } from "../lib/types";

const TRIGGER_LABELS: Record<string, string> = {
  join: "on join",
  role_add: "on role added",
  role_remove: "on role removed",
};
const TARGET_LABELS: Record<string, string> = { user: "Members", bot: "Bots", all: "Everyone" };

/** Shows what a rule actually produces, with the affixes highlighted. */
function NickPreview({ prefix, suffix }: { prefix: string | null; suffix: string | null }) {
  return (
    <span className="font-mono text-[13px]">
      {prefix && <span className="text-brand">{prefix}</span>}
      <span className="text-ink-2">Username</span>
      {suffix && <span className="text-brand">{suffix}</span>}
    </span>
  );
}

export default function DashboardAutonickClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError, postConfig } =
    useGuildConfig<AutonickConfigResponse>(guildId, "autonick-config", "Couldn't load the autonick rules.");
  const [pending, setPending] = useState<string | null>(null);

  const [target, setTarget] = useState("user");
  const [trigger, setTrigger] = useState("join");
  const [roleId, setRoleId] = useState("");
  const [prefix, setPrefix] = useState("");
  const [suffix, setSuffix] = useState("");

  const needsRole = trigger === "role_add" || trigger === "role_remove";
  const atCap = !!data && data.rules.length >= data.max;
  const canCreate = (!!prefix || !!suffix) && (!needsRole || !!roleId);

  async function toggle(rule: AutonickRule) {
    setPending(rule.id);
    setError(null);
    try {
      await postConfig({ action: "toggle", id: rule.id });
      setData((prev) =>
        prev ? { ...prev, rules: prev.rules.map((r) => (r.id === rule.id ? { ...r, enabled: !r.enabled } : r)) } : prev
      );
      toast(`Rule ${rule.enabled ? "paused" : "resumed"}.`);
    } catch (e) {
      toast((e as Error).message, "error");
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
      toast("Rule deleted.");
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  async function createRule(e: FormEvent) {
    e.preventDefault();
    if (needsRole && !roleId) {
      toast("Pick a role for this trigger.", "error");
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
      toast("Rule created.");
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  return (
    <DashboardConfigPage
      title="Autonick"
      description="Automatically add a prefix or suffix to a member's nickname when they join or gain a role."
      active="autonick"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      meta={
        data ? (
          <span className={`tabular-nums ${atCap ? "badge-warn" : "badge-neutral"}`}>
            {data.rules.length} of {data.max} rules
          </span>
        ) : null
      }
    >
      {data && (
        <div className="space-y-6">
          {data.rules.length === 0 ? (
            <EmptyState
              icon={UserCog}
              title="No rules yet"
              message="Create a rule below to tag members automatically as they join or change roles."
            />
          ) : (
            <div className="stack">
              {data.rules.map((rule) => (
                <div key={rule.id} className={`stack-row ${rule.enabled ? "" : "opacity-60"}`}>
                  <div className="min-w-0 flex-1">
                    <p className="flex flex-wrap items-center gap-x-1.5 text-sm text-ink">
                      <span className="font-medium">{TARGET_LABELS[rule.target] ?? rule.target}</span>
                      <span className="text-ink-3">{TRIGGER_LABELS[rule.trigger] ?? rule.trigger}</span>
                      {rule.role_name && <span className="badge-neutral">{rule.role_name}</span>}
                    </p>
                    <p className="mt-1">
                      <NickPreview prefix={rule.prefix} suffix={rule.suffix} />
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <Switch
                      checked={rule.enabled}
                      busy={pending === rule.id}
                      onChange={() => toggle(rule)}
                      label={`Toggle this autonick rule`}
                    />
                    <ConfirmButton
                      label="Delete this autonick rule"
                      idleText="Delete"
                      disabled={pending === rule.id}
                      onConfirm={() => remove(rule)}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}

          {atCap ? (
            <p className="rounded-lg border border-line bg-surface-1 px-4 py-3 text-sm text-ink-2">
              You&apos;ve reached the maximum of {data.max} rules. Delete one to add another.
            </p>
          ) : (
            <form onSubmit={createRule} className="card p-4">
              <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">New rule</p>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="an-target" className="label">Applies to</label>
                  <Select id="an-target" value={target} onChange={(e) => setTarget(e.target.value)}>
                    <option value="user">Members</option>
                    <option value="bot">Bots</option>
                    <option value="all">Everyone</option>
                  </Select>
                </div>
                <div>
                  <label htmlFor="an-trigger" className="label">When</label>
                  <Select
                    id="an-trigger"
                    value={trigger}
                    onChange={(e) => {
                      setTrigger(e.target.value);
                      setRoleId("");
                    }}
                  >
                    <option value="join">They join the server</option>
                    <option value="role_add">They gain a role</option>
                    <option value="role_remove">They lose a role</option>
                  </Select>
                </div>
              </div>

              {needsRole && (
                <div className="mt-3">
                  <label htmlFor="an-role" className="label">Which role</label>
                  <Select id="an-role" value={roleId} onChange={(e) => setRoleId(e.target.value)}>
                    <option value="">Select a role...</option>
                    {data.roles.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name}
                      </option>
                    ))}
                  </Select>
                </div>
              )}

              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="an-prefix" className="label">Prefix</label>
                  <input
                    id="an-prefix"
                    type="text"
                    value={prefix}
                    onChange={(e) => setPrefix(e.target.value)}
                    placeholder="[NEW] "
                    maxLength={16}
                    className="field font-mono"
                  />
                </div>
                <div>
                  <label htmlFor="an-suffix" className="label">Suffix</label>
                  <input
                    id="an-suffix"
                    type="text"
                    value={suffix}
                    onChange={(e) => setSuffix(e.target.value)}
                    placeholder=" | Guest"
                    maxLength={16}
                    className="field font-mono"
                  />
                </div>
              </div>

              <div className="mt-3 flex items-center gap-3 rounded-lg border border-line bg-surface-2 px-3 py-2.5">
                <span className="shrink-0 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">
                  Result
                </span>
                <NickPreview prefix={prefix || null} suffix={suffix || null} />
              </div>

              <button type="submit" disabled={pending === "create" || !canCreate} className="btn-primary btn-md mt-3">
                <Plus className="h-4 w-4" aria-hidden="true" />
                Create rule
              </button>
              {!canCreate && <p className="hint">Add a prefix or a suffix{needsRole ? " and pick a role" : ""} first.</p>}
            </form>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
