"use client";

import { useEffect, useMemo, useState } from "react";
import { useSession } from "./useSession";
import type {
  GuildConfigResponse,
  PrefixConfigResponse,
  LogConfigResponse,
  AliasConfigResponse,
  StickyConfigResponse,
  AutonickConfigResponse,
  StatusroleConfigResponse,
  SlowmodeConfigResponse,
} from "./types";

/**
 * One feature's answer to "is this set up, and how much?".
 *
 * `active` drives the dot and the ordering on the overview; `summary` is the
 * one line a server admin reads instead of opening the page.
 */
export interface FeatureStatus {
  /** Matches a GUILD_NAV key. */
  key: string;
  state: "loading" | "ready" | "error";
  /** True when the admin has actually configured something here. */
  active: boolean;
  summary: string;
  /** Filled counts for features with a cap, so the overview can show n/max. */
  count?: number;
  max?: number;
}

const FEATURE_KEYS = ["prefix", "log", "alias", "sticky", "autonick", "statusrole", "slowmode"] as const;

function loading(key: string): FeatureStatus {
  return { key, state: "loading", active: false, summary: "" };
}

/**
 * Fetches every per-server config in parallel and normalises each into a
 * one-line status.
 *
 * Deliberately parallel rather than sequential: these are seven independent
 * small documents, and each card renders the moment its own request lands, so
 * the page is useful before the slowest one returns.
 */
export function useServerOverview(guildId: string | null) {
  const { session, authedFetch } = useSession();
  const [config, setConfig] = useState<GuildConfigResponse | null>(null);
  const [configError, setConfigError] = useState<string | null>(null);
  const [features, setFeatures] = useState<Record<string, FeatureStatus>>(() =>
    Object.fromEntries(FEATURE_KEYS.map((k) => [k, loading(k)]))
  );

  useEffect(() => {
    if (!session?.token || !guildId) return;
    let cancelled = false;

    const get = <T,>(endpoint: string): Promise<T> =>
      authedFetch(`/dashboard/guilds/${guildId}/${endpoint}`).then((r) => {
        if (!r.ok) throw new Error(String(r.status));
        return r.json() as Promise<T>;
      });

    const put = (s: FeatureStatus) => {
      if (!cancelled) setFeatures((prev) => ({ ...prev, [s.key]: s }));
    };
    const failed = (key: string) => put({ key, state: "error", active: false, summary: "Couldn't load" });

    get<GuildConfigResponse>("config")
      .then((d) => !cancelled && setConfig(d))
      .catch(() => !cancelled && setConfigError("Couldn't load this server's configuration."));

    get<PrefixConfigResponse>("prefix-config")
      .then((d) =>
        put({
          key: "prefix",
          state: "ready",
          active: !!d.prefix,
          summary: d.prefix ? `Custom prefix ${d.prefix}` : `Default ${d.default_prefix}`,
        })
      )
      .catch(() => failed("prefix"));

    get<LogConfigResponse>("log-config")
      .then((d) => {
        const types = d.categories.flatMap((c) => c.types);
        const routed = types.filter((t) => t.channel_id).length;
        put({
          key: "log",
          state: "ready",
          active: routed > 0,
          summary: routed ? `${routed} of ${types.length} events routed` : "No events routed",
          count: routed,
          max: types.length,
        });
      })
      .catch(() => failed("log"));

    get<AliasConfigResponse>("alias-config")
      .then((d) => {
        const n = d.aliases?.length ?? 0;
        put({
          key: "alias",
          state: "ready",
          active: n > 0,
          summary: n ? `${n} alias${n === 1 ? "" : "es"}` : "No aliases",
          count: n,
        });
      })
      .catch(() => failed("alias"));

    get<StickyConfigResponse>("sticky-config")
      .then((d) => {
        const n = d.stickies?.length ?? 0;
        const live = d.stickies?.filter((s) => s.is_active).length ?? 0;
        put({
          key: "sticky",
          state: "ready",
          active: n > 0,
          summary: n ? `${live} posting, ${n} total` : "None set up",
          count: n,
          max: d.max,
        });
      })
      .catch(() => failed("sticky"));

    get<AutonickConfigResponse>("autonick-config")
      .then((d) => {
        const n = d.rules?.length ?? 0;
        const on = d.rules?.filter((r) => r.enabled).length ?? 0;
        put({
          key: "autonick",
          state: "ready",
          active: n > 0,
          summary: n ? `${on} of ${n} rules active` : "No rules",
          count: n,
          max: d.max,
        });
      })
      .catch(() => failed("autonick"));

    get<StatusroleConfigResponse>("statusrole-config")
      .then((d) =>
        put({
          key: "statusrole",
          state: "ready",
          active: !!d.config,
          summary: !d.config
            ? "Not configured"
            : d.config.enabled
              ? `Assigning ${d.config.role_name ?? "a role"}`
              : "Configured, paused",
        })
      )
      .catch(() => failed("statusrole"));

    get<SlowmodeConfigResponse>("slowmode-config")
      .then((d) => {
        const n = d.channels?.length ?? 0;
        put({
          key: "slowmode",
          state: "ready",
          active: n > 0,
          summary: n ? `${n} channel${n === 1 ? "" : "s"} managed` : "No channels",
          count: n,
          max: d.max,
        });
      })
      .catch(() => failed("slowmode"));

    return () => {
      cancelled = true;
    };
  }, [session, guildId, authedFetch]);

  const modules = useMemo(() => {
    if (!config) return null;
    const keys = Object.keys(config.categories);
    return {
      total: keys.length,
      enabled: keys.filter((k) => config.categories[k]).length,
      commandsEnabled: config.commands.filter((c) => c.enabled && config.categories[c.category]).length,
      commandsTotal: config.commands.length,
    };
  }, [config]);

  const list = FEATURE_KEYS.map((k) => features[k]);
  const settled = list.filter((f) => f.state !== "loading");

  return {
    session,
    config,
    configError,
    features,
    list,
    modules,
    /** True once every request has resolved either way. */
    done: settled.length === FEATURE_KEYS.length,
    configuredCount: list.filter((f) => f.active).length,
    /** A server where nothing at all has been set up yet. */
    isFresh: settled.length === FEATURE_KEYS.length && list.every((f) => !f.active),
  };
}
