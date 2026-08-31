import type { DashboardGuild } from "./types";

/*
 * The per-setting endpoints (prefix-config, log-config, …) return only their own
 * data - no server name or icon. Without this the app rail would show "Select a
 * server" on every sub-page even though you clearly are inside one.
 *
 * The server list already carries name + icon, so cache it there and read it
 * back anywhere. Purely cosmetic context: every path renders correctly on a
 * miss, so a cleared cache costs nothing.
 */

const KEY = "tether_guilds";

type Cache = Record<string, { name: string; icon_url: string | null }>;

function read(): Cache {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.localStorage.getItem(KEY) || "{}") as Cache;
  } catch {
    return {};
  }
}

export function cacheGuilds(guilds: DashboardGuild[]): void {
  try {
    const next: Cache = {};
    for (const g of guilds) next[g.id] = { name: g.name, icon_url: g.icon_url };
    window.localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    /* storage unavailable (private mode, quota) - context just stays blank */
  }
}

export function cachedGuild(guildId: string | null): { name: string; icon_url: string | null } | null {
  if (!guildId) return null;
  return read()[guildId] ?? null;
}

/** Every cached server, for the palette's server switcher. */
export function cachedGuildList(): DashboardGuild[] {
  return Object.entries(read())
    .map(([id, g]) => ({ id, name: g.name, icon_url: g.icon_url }))
    .sort((a, b) => a.name.localeCompare(b.name));
}
