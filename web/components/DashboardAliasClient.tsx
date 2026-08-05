"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import Select from "./Select";
import EmptyState from "./EmptyState";
import { useGuildConfig } from "../lib/useGuildConfig";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import type { AliasConfigResponse, CatalogCommand } from "../lib/types";

export default function DashboardAliasClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<AliasConfigResponse>(
    guildId,
    "alias-config",
    "Failed to load aliases."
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

  async function addAlias(e: FormEvent) {
    e.preventDefault();
    const trimmedName = name.trim().toLowerCase();
    const target = [command, subcommand, extra.trim()].filter(Boolean).join(" ");
    if (!trimmedName || !command) return;
    setPending("add");
    setError(null);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/alias-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: trimmedName, target }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't add that alias.");
      setData((prev) => ({
        aliases: [
          ...(prev?.aliases ?? []).filter((a) => a.name !== trimmedName),
          { name: trimmedName, target },
        ].sort((a, b) => a.name.localeCompare(b.name)),
      }));
      setName("");
      setCommand("");
      setSubcommand("");
      setExtra("");
    } catch (e) {
      setError((e as Error).message);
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
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  }

  return (
    <DashboardConfigPage
      title="Aliases"
      description={
        <>
          Create shortcuts to existing commands, e.g. <code className="text-brand">bl</code> &rarr;{" "}
          <code className="text-brand">ban --silent</code>.
        </>
      }
      guildId={guildId}
      session={session}
      error={error}
      loading={!aliases}
    >
      {aliases && (
        <>
          <form onSubmit={addAlias} className="flex flex-col sm:flex-row gap-2 mb-8">
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="alias name"
              maxLength={32}
              spellCheck={false}
              className="input sm:w-40 font-mono"
            />
            <Select
              value={command}
              onChange={(e) => {
                setCommand(e.target.value);
                setSubcommand("");
              }}
              className="sm:w-48"
            >
              <option value="">Select a command...</option>
              {commands?.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name}
                </option>
              ))}
            </Select>
            {subcommands.length > 0 && (
              <Select value={subcommand} onChange={(e) => setSubcommand(e.target.value)} className="sm:w-40">
                <option value="">(none)</option>
                {subcommands.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </Select>
            )}
            <input
              type="text"
              value={extra}
              onChange={(e) => setExtra(e.target.value)}
              placeholder="extra args, e.g. --silent"
              maxLength={200}
              spellCheck={false}
              className="input flex-1 min-w-0 font-mono"
            />
            <button
              type="submit"
              disabled={pending === "add" || !name.trim() || !command}
              className="btn-primary px-5 font-medium text-sm shrink-0 disabled:opacity-50"
            >
              Add
            </button>
          </form>

          {aliases.length === 0 ? (
            <EmptyState message="No aliases configured yet." />
          ) : (
            <div className="space-y-2">
              {aliases.map((a) => (
                <div key={a.name} className="list-row">
                  <div className="min-w-0 flex items-baseline gap-2">
                    <code className="text-sm text-brand font-mono shrink-0">{a.name}</code>
                    <span className="text-zinc-600 shrink-0">&rarr;</span>
                    <code className="text-sm text-zinc-400 font-mono truncate min-w-0 flex-1">{a.target}</code>
                  </div>
                  <button
                    onClick={() => removeAlias(a.name)}
                    disabled={pending === a.name}
                    className="text-xs text-red-400 hover:underline shrink-0 disabled:opacity-50"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </DashboardConfigPage>
  );
}
