"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import DashboardConfigPage from "./DashboardConfigPage";
import { useGuildConfig } from "../lib/useGuildConfig";
import type { PrefixConfigResponse } from "../lib/types";

export default function DashboardPrefixClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<PrefixConfigResponse>(
    guildId,
    "prefix-config",
    "Failed to load prefix config."
  );
  const [input, setInput] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (data) setInput(data.prefix ?? "");
  }, [data]);

  async function save(prefix: string | null) {
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/prefix-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prefix }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't update the prefix.");
      setData((prev) => (prev ? { ...prev, prefix } : prev));
      setInput(prefix ?? "");
      setSaved(true);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <DashboardConfigPage
      title="Prefix"
      description="Set a custom prefix for text commands. Slash commands aren't affected."
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-lg"
    >
      {data && (
        <>
          <p className="text-xs text-zinc-400 uppercase tracking-wide mb-2">Current prefix</p>
          <p className="text-2xl font-mono text-white mb-6">
            {data.prefix ?? data.default_prefix}
            {!data.prefix && <span className="text-xs text-zinc-500 ml-2 align-middle">(default)</span>}
          </p>

          <label htmlFor="prefix-input" className="sr-only">New prefix</label>
          <div className="flex gap-2">
            <input
              id="prefix-input"
              type="text"
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                setSaved(false);
              }}
              placeholder={data.default_prefix}
              maxLength={10}
              spellCheck={false}
              className="input flex-1 min-w-0 px-4 py-3 font-mono"
            />
            <button
              onClick={() => save(input)}
              disabled={saving || !input.trim()}
              className="btn-primary px-5 font-medium text-sm shrink-0 disabled:opacity-50"
            >
              Save
            </button>
          </div>
          {saved && <p className="text-xs text-emerald-400 mt-2">Saved.</p>}
          {data.prefix && (
            <button
              onClick={() => save(null)}
              disabled={saving}
              className="text-xs text-zinc-400 hover:text-white transition-colors mt-4 disabled:opacity-50"
            >
              Reset to default ({data.default_prefix})
            </button>
          )}
        </>
      )}
    </DashboardConfigPage>
  );
}
