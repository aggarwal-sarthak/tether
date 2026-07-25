"use client";

import { useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { AliasConfigResponse } from "../lib/types";

export default function DashboardAliasClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<AliasConfigResponse>(
    guildId,
    "alias-config",
    "Failed to load aliases."
  );
  const aliases = data?.aliases ?? null;
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [pending, setPending] = useState<string | null>(null);

  async function addAlias(e: FormEvent) {
    e.preventDefault();
    const trimmedName = name.trim().toLowerCase();
    if (!trimmedName || !target.trim()) return;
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
          { name: trimmedName, target: target.trim() },
        ].sort((a, b) => a.name.localeCompare(b.name)),
      }));
      setName("");
      setTarget("");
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
              className="sm:w-40 bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2.5 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
            />
            <input
              type="text"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder="target command, e.g. ban --silent"
              maxLength={200}
              spellCheck={false}
              className="flex-1 min-w-0 bg-zinc-950 border border-zinc-800 text-white rounded-md px-3 py-2.5 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
            />
            <button
              type="submit"
              disabled={pending === "add" || !name.trim() || !target.trim()}
              className="btn-primary px-5 rounded-md font-medium text-sm shrink-0 disabled:opacity-50"
            >
              Add
            </button>
          </form>

          {aliases.length === 0 ? (
            <p className="text-sm text-zinc-400">No aliases configured yet.</p>
          ) : (
            <div className="space-y-2">
              {aliases.map((a) => (
                <div key={a.name} className="surface rounded-lg px-4 py-3 flex items-center justify-between gap-4">
                  <div className="min-w-0 flex items-baseline gap-2">
                    <code className="text-sm text-brand font-mono shrink-0">{a.name}</code>
                    <span className="text-zinc-600 shrink-0">&rarr;</span>
                    <code className="text-sm text-zinc-300 font-mono truncate min-w-0 flex-1">{a.target}</code>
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
