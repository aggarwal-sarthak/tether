"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Copy, Info, ServerOff, Check } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import EmptyState from "./EmptyState";
import { useSession } from "../lib/useSession";
import { GUILD_SETTINGS } from "../lib/dashboardNav";
import { toast } from "../lib/toast";
import type {
  DashboardGuild,
  GuildConfigResponse,
  PrefixConfigResponse,
  AliasConfigResponse,
} from "../lib/types";

/**
 * Settings whose payloads are plain strings or names, and so mean the same
 * thing in any server. Everything else is keyed on channel or role IDs, which
 * exist only in the server that owns them - copying those would write IDs the
 * target has never heard of.
 */
const PORTABLE_KEYS = ["prefix", "alias", "modules"];
const BLOCKED = GUILD_SETTINGS.filter((s) => !PORTABLE_KEYS.includes(s.key));

interface PlanItem {
  endpoint: string;
  body: Record<string, unknown>;
  label: string;
  group: string;
}

interface Portable {
  prefix: PrefixConfigResponse;
  alias: AliasConfigResponse;
  config: GuildConfigResponse;
}

/** Only what actually differs. A blind replay would be ~70 writes every time. */
function buildPlan(from: Portable, to: Portable): PlanItem[] {
  const plan: PlanItem[] = [];

  if ((from.prefix.prefix ?? null) !== (to.prefix.prefix ?? null)) {
    plan.push({
      endpoint: "prefix-config",
      body: { prefix: from.prefix.prefix },
      label: from.prefix.prefix ? `Prefix ${from.prefix.prefix}` : "Reset prefix to default",
      group: "Prefix",
    });
  }

  const targetAliases = new Map((to.alias.aliases ?? []).map((a) => [a.name, a.target]));
  for (const alias of from.alias.aliases ?? []) {
    if (targetAliases.get(alias.name) !== alias.target) {
      plan.push({
        endpoint: "alias-config",
        body: { name: alias.name, target: alias.target },
        label: `/${alias.name}`,
        group: "Aliases",
      });
    }
  }

  for (const [category, enabled] of Object.entries(from.config.categories ?? {})) {
    if (to.config.categories?.[category] !== enabled) {
      plan.push({
        endpoint: "config",
        body: { category, enabled },
        label: `${category} module ${enabled ? "on" : "off"}`,
        group: "Modules",
      });
    }
  }

  const targetCommands = new Map((to.config.commands ?? []).map((c) => [c.name, c.enabled]));
  for (const cmd of from.config.commands ?? []) {
    // A command the target doesn't have is one this bot build doesn't ship.
    if (!targetCommands.has(cmd.name)) continue;
    if (targetCommands.get(cmd.name) !== cmd.enabled) {
      plan.push({
        endpoint: "config",
        body: { command: cmd.name, enabled: cmd.enabled },
        label: `/${cmd.name} ${cmd.enabled ? "on" : "off"}`,
        group: "Commands",
      });
    }
  }

  return plan;
}

export default function DashboardCopyClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch } = useSession();

  const [guilds, setGuilds] = useState<DashboardGuild[] | null>(null);
  const [sourceId, setSourceId] = useState("");
  const [plan, setPlan] = useState<PlanItem[] | null>(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const [failures, setFailures] = useState<string[]>([]);
  const [applied, setApplied] = useState(false);

  const portable = useCallback(
    async (id: string): Promise<Portable> => {
      const get = async <T,>(endpoint: string): Promise<T> => {
        const res = await authedFetch(`/dashboard/guilds/${id}/${endpoint}`);
        if (!res.ok) throw new Error(`Couldn't read ${endpoint} from that server.`);
        return res.json() as Promise<T>;
      };
      const [prefix, alias, config] = await Promise.all([
        get<PrefixConfigResponse>("prefix-config"),
        get<AliasConfigResponse>("alias-config"),
        get<GuildConfigResponse>("config"),
      ]);
      return { prefix, alias, config };
    },
    [authedFetch]
  );

  useEffect(() => {
    if (!session?.token) return;
    authedFetch("/dashboard/guilds")
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Couldn't load your servers."))))
      .then(setGuilds)
      .catch((e) => setError((e as Error).message));
  }, [session, authedFetch]);

  async function compare(id: string) {
    setSourceId(id);
    setPlan(null);
    setApplied(false);
    setFailures([]);
    if (!id || !guildId) return;
    setComparing(true);
    setError(null);
    try {
      const [from, to] = await Promise.all([portable(id), portable(guildId)]);
      setPlan(buildPlan(from, to));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setComparing(false);
    }
  }

  async function apply() {
    if (!plan?.length) return;
    setProgress({ done: 0, total: plan.length });
    const failed: string[] = [];

    // Sequential on purpose: these are writes to one server, and a burst of
    // seventy parallel POSTs is how you get rate limited.
    for (let i = 0; i < plan.length; i++) {
      const item = plan[i];
      try {
        const res = await authedFetch(`/dashboard/guilds/${guildId}/${item.endpoint}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(item.body),
        });
        if (!res.ok) throw new Error();
      } catch {
        failed.push(item.label);
      }
      setProgress({ done: i + 1, total: plan.length });
    }

    setProgress(null);
    setFailures(failed);
    setApplied(true);
    setPlan(null);
    const ok = plan.length - failed.length;
    if (failed.length) toast(`${ok} of ${plan.length} settings copied. ${failed.length} failed.`, "error");
    else toast(`${ok} setting${ok === 1 ? "" : "s"} copied.`);
  }

  const others = (guilds ?? []).filter((g) => g.id !== guildId);
  const groups = [...new Set(plan?.map((p) => p.group) ?? [])];

  return (
    <DashboardConfigPage
      title="Copy settings"
      description="Bring a prefix, aliases, and the module and command layout across from another server you administrate."
      active="copy"
      guildId={guildId}
      session={session}
      error={error}
      loading={!guilds}
      maxWidth="max-w-2xl"
    >
      {guilds && others.length === 0 && (
        <EmptyState
          icon={ServerOff}
          title="Nothing to copy from"
          message="This is the only server where you're an administrator and Tether is present."
        />
      )}

      {guilds && others.length > 0 && (
        <div className="space-y-4">
          <div>
            <label htmlFor="copy-source" className="label">Copy from</label>
            <Select
              id="copy-source"
              value={sourceId}
              disabled={comparing || !!progress}
              onChange={(e) => compare(e.target.value)}
            >
              <option value="">Choose a server...</option>
              {others.map((g) => (
                <option key={g.id} value={g.id}>{g.name}</option>
              ))}
            </Select>
            <p className="hint">Settings are read from that server. Nothing there is changed.</p>
          </div>

          {comparing && <div className="skeleton h-24" />}

          {plan && plan.length === 0 && (
            <div className="msg-ok" role="status">
              <Check className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">
                Already identical. Every portable setting here matches that server.
              </span>
            </div>
          )}

          {plan && plan.length > 0 && (
            <div className="card overflow-hidden">
              <div className="border-b border-line px-4 py-2.5">
                <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">
                  Will change
                </span>
              </div>
              <div className="divide-y divide-line-soft">
                {groups.map((group) => {
                  const items = plan.filter((p) => p.group === group);
                  return (
                    <div key={group} className="px-4 py-3">
                      <p className="text-sm font-medium text-ink">
                        {group}
                        <span className="ml-2 font-normal tabular-nums text-ink-3">{items.length}</span>
                      </p>
                      <p className="mt-1 font-mono text-[12px] leading-relaxed text-ink-2">
                        {items.slice(0, 6).map((i) => i.label).join(", ")}
                        {items.length > 6 && ` and ${items.length - 6} more`}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {progress && (
            <div className="card p-4" role="status" aria-live="polite">
              <p className="text-sm text-ink">
                Applying {progress.done} of {progress.total}...
              </p>
              <span className="mt-2 block h-1 overflow-hidden rounded-full bg-surface-3">
                <span
                  className="block h-full bg-brand transition-[width] duration-200"
                  style={{ width: `${Math.round((progress.done / progress.total) * 100)}%` }}
                />
              </span>
            </div>
          )}

          {applied && failures.length > 0 && (
            <div className="msg-error" role="alert">
              <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="text-ink">
                These didn&apos;t apply: <span className="font-mono">{failures.join(", ")}</span>. Everything else
                copied.
              </span>
            </div>
          )}

          {plan && plan.length > 0 && !progress && (
            <button onClick={apply} className="btn-primary btn-md">
              <Copy className="h-4 w-4" aria-hidden="true" />
              Apply {plan.length} change{plan.length === 1 ? "" : "s"}
            </button>
          )}

          {/* Stated up front, not discovered afterwards: these look copyable
              and are not, and silence would read as a bug. */}
          <div className="msg-ok border-line bg-surface-1 text-ink-2" role="note">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-ink-3" aria-hidden="true" />
            <span>
              <span className="text-ink">{BLOCKED.map((b) => b.label).join(", ")}</span>{" "}
              can&apos;t be copied. They point at channels and roles that only exist in the server they were
              set up in.
            </span>
          </div>
        </div>
      )}
    </DashboardConfigPage>
  );
}
