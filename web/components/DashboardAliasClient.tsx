"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { ArrowRight, Plus, Repeat2 } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import EmptyState from "./EmptyState";
import ConfirmButton from "./ConfirmButton";
import Cmd from "./Cmd";
import { useGuildConfig } from "../lib/useGuildConfig";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { toast } from "../lib/toast";
import type { AliasConfigResponse, CatalogCommand } from "../lib/types";

export default function DashboardAliasClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<AliasConfigResponse>(
    guildId,
    "alias-config",
    "Couldn't load this server's aliases."
  );
  const aliases = data?.aliases ?? null;
  const [commands, setCommands] = useState<CatalogCommand[] | null>(null);
  const [name, setName] = useState("");
  const [command, setCommand] = useState("");
  const [subcommand, setSubcommand] = useState("");
  const [extra, setExtra] = useState("");
  const [pending, setPending] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/commands`, API_FETCH_OPTIONS)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setCommands)
      .catch(() => setError("Couldn't load the command list. Refresh to try again."));
  }, [setError]);

  const subcommands = commands?.find((c) => c.name === command)?.subcommands ?? [];
  const target = [command, subcommand, extra.trim()].filter(Boolean).join(" ");
  const canAdd = !!name.trim() && !!command;

  async function addAlias(e: FormEvent) {
    e.preventDefault();
    const trimmed = name.trim().toLowerCase();
    if (!trimmed || !command) return;
    setPending("add");
    setError(null);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/alias-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: trimmed, target }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't add that alias.");
      setData(() => ({
        aliases: [
          ...(aliases ?? []).filter((a) => a.name !== trimmed),
          { name: trimmed, target },
        ].sort((a, b) => a.name.localeCompare(b.name)),
      }));
      setName("");
      setCommand("");
      setSubcommand("");
      setExtra("");
      toast(`Alias /${trimmed} created.`);
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  async function removeAlias(aliasName: string) {
    setPending(aliasName);
    setError(null);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/alias-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: aliasName, target: null }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't remove that alias.");
      setData((prev) => (prev ? { aliases: prev.aliases.filter((a) => a.name !== aliasName) } : prev));
      toast(`Alias /${aliasName} removed.`);
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setPending(null);
    }
  }

  return (
    <DashboardConfigPage
      title="Aliases"
      description="Give a long command a short name. Aliases run exactly as if the full command had been typed."
      active="alias"
      guildId={guildId}
      session={session}
      error={error}
      loading={!aliases}
      meta={aliases ? <span className="badge-neutral tabular-nums">{aliases.length} defined</span> : null}
    >
      {aliases && (
        <div className="space-y-6">
          <form onSubmit={addAlias} className="card p-4">
            <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">New alias</p>

            <div className="grid gap-3 sm:grid-cols-[minmax(0,10rem)_1fr]">
              <div>
                <label htmlFor="alias-name" className="label">Shortcut</label>
                <input
                  id="alias-name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="bl"
                  maxLength={32}
                  spellCheck={false}
                  autoComplete="off"
                  className="field font-mono"
                />
              </div>
              <div>
                <label htmlFor="alias-command" className="label">Runs this command</label>
                <div className="flex gap-2">
                  <Select
                    id="alias-command"
                    value={command}
                    onChange={(e) => {
                      setCommand(e.target.value);
                      setSubcommand("");
                    }}
                    className="min-w-0 flex-1"
                  >
                    <option value="">Select a command...</option>
                    {commands?.map((c) => (
                      <option key={c.name} value={c.name}>
                        {c.name}
                      </option>
                    ))}
                  </Select>
                  {subcommands.length > 0 && (
                    <Select
                      value={subcommand}
                      onChange={(e) => setSubcommand(e.target.value)}
                      aria-label="Subcommand"
                      className="w-36 shrink-0"
                    >
                      <option value="">(none)</option>
                      {subcommands.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </Select>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-3">
              <label htmlFor="alias-extra" className="label">Extra arguments (optional)</label>
              <input
                id="alias-extra"
                type="text"
                value={extra}
                onChange={(e) => setExtra(e.target.value)}
                placeholder="--silent"
                maxLength={200}
                spellCheck={false}
                autoComplete="off"
                className="field font-mono"
              />
            </div>

            {/* Show the mapping before it's committed - an alias is a rewrite
                rule, and rewrite rules are worth reading back. */}
            {canAdd && (
              <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-line bg-surface-2 px-3 py-2.5 text-sm">
                <Cmd name={name.trim().toLowerCase()} />
                <ArrowRight className="h-3.5 w-3.5 shrink-0 text-ink-3" aria-hidden="true" />
                <Cmd name={target} />
              </div>
            )}

            <button type="submit" disabled={pending === "add" || !canAdd} className="btn-primary btn-md mt-3">
              <Plus className="h-4 w-4" aria-hidden="true" />
              Create alias
            </button>
          </form>

          {aliases.length === 0 ? (
            <EmptyState
              icon={Repeat2}
              title="No aliases yet"
              message="Create one above to give a frequently used command a shorter name."
            />
          ) : (
            <div className="stack">
              {aliases.map((a) => (
                <div key={a.name} className="stack-row">
                  <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                    <Cmd name={a.name} />
                    <ArrowRight className="h-3.5 w-3.5 shrink-0 text-ink-3" aria-hidden="true" />
                    <code className="truncate font-mono text-[13px] text-ink-2">/{a.target}</code>
                  </div>
                  <ConfirmButton
                    label={`Remove alias ${a.name}`}
                    disabled={pending === a.name}
                    onConfirm={() => removeAlias(a.name)}
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
