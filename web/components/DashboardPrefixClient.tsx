"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { RotateCcw } from "lucide-react";
import DashboardConfigPage from "./DashboardConfigPage";
import { useGuildConfig } from "../lib/useGuildConfig";
import { toast } from "../lib/toast";
import type { PrefixConfigResponse } from "../lib/types";

export default function DashboardPrefixClient() {
  const params = useSearchParams();
  const guildId = params.get("id");
  const { session, authedFetch, data, setData, error, setError } = useGuildConfig<PrefixConfigResponse>(
    guildId,
    "prefix-config",
    "Couldn't load the prefix settings."
  );
  const [input, setInput] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (data) setInput(data.prefix ?? "");
  }, [data]);

  const current = data?.prefix ?? data?.default_prefix ?? "";
  const isDefault = !data?.prefix;
  const dirty = data ? input.trim() !== (data.prefix ?? "") : false;
  // Preview tracks what you've typed, falling back to what's actually saved.
  const preview = (input.trim() || current) + "help";

  async function save(prefix: string | null) {
    setSaving(true);
    setError(null);
    try {
      const res = await authedFetch(`/dashboard/guilds/${guildId}/prefix-config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prefix }),
      });
      if (!res.ok) throw new Error((await res.text()) || "Couldn't update the prefix.");
      setData((prev) => (prev ? { ...prev, prefix } : prev));
      setInput(prefix ?? "");
      toast(prefix ? `Prefix set to ${prefix}` : "Prefix reset to default.");
    } catch (e) {
      toast((e as Error).message, "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <DashboardConfigPage
      title="Prefix"
      description={<>The character your members type before a text command. Slash commands are unaffected.</>}
      active="prefix"
      guildId={guildId}
      session={session}
      error={error}
      loading={!data}
      maxWidth="max-w-xl"
    >
      {data && (
        <div className="space-y-4">
          {/* Live preview: the point of a prefix is how the command reads, so
              show that rather than the raw value in isolation. */}
          <div className="card overflow-hidden">
            <div className="flex items-center justify-between gap-4 border-b border-line px-4 py-2.5">
              <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">Preview</span>
              {isDefault && <span className="badge-neutral">Default</span>}
            </div>
            <div className="px-4 py-6 text-center">
              <p className="font-mono text-2xl text-ink">
                <span className="text-brand">{input.trim() || current}</span>
                <span className="text-ink-2">help</span>
                <span className="ml-0.5 inline-block h-6 w-px translate-y-1 bg-brand animate-caret" aria-hidden="true" />
              </p>
              <p className="mt-2 text-xs text-ink-3">
                {dirty ? "Unsaved - press Save to apply" : `Members run ${preview} today`}
              </p>
            </div>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (dirty && input.trim()) save(input.trim());
            }}
          >
            <label htmlFor="prefix-input" className="label">New prefix</label>
            <div className="flex gap-2">
              <input
                id="prefix-input"
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={data.default_prefix}
                maxLength={10}
                spellCheck={false}
                autoComplete="off"
                className="field flex-1 font-mono"
              />
              <button type="submit" disabled={saving || !input.trim() || !dirty} className="btn-primary btn-md shrink-0">
                {saving ? "Saving..." : "Save"}
              </button>
            </div>
            <p className="hint">Up to 10 characters. Avoid characters other bots already use.</p>
          </form>

          {data.prefix && (
            <button onClick={() => save(null)} disabled={saving} className="btn-ghost btn-sm -ml-3.5">
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset to {data.default_prefix}
            </button>
          )}
        </div>
      )}
    </DashboardConfigPage>
  );
}
