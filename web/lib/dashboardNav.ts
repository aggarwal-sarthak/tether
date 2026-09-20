import {
  Gauge,
  LayoutGrid,
  Terminal,
  ScrollText,
  Repeat2,
  Pin,
  UserCog,
  ShieldCheck,
  Timer,
  History,
  Copy,
  type LucideIcon,
} from "lucide-react";

export interface GuildNavItem {
  key: string;
  /** Appended to /dashboard/guild - empty string is the overview. */
  path: string;
  label: string;
  icon: LucideIcon;
  /** One-line description, used by the palette and the overview cards. */
  hint: string;
}

/** The server's home: what's set up, what isn't, and where to go next. */
export const OVERVIEW_ITEM: GuildNavItem = {
  key: "overview",
  path: "",
  label: "Overview",
  icon: Gauge,
  hint: "Everything at a glance",
};

/** Who changed what. A record, not a setting, so it sits with the overview. */
export const AUDIT_ITEM: GuildNavItem = {
  key: "audit",
  path: "/audit",
  label: "Audit log",
  icon: History,
  hint: "Who changed what, and when",
};

/** Bring portable settings over from another server you administrate. */
export const COPY_ITEM: GuildNavItem = {
  key: "copy",
  path: "/copy",
  label: "Copy settings",
  icon: Copy,
  hint: "Reuse another server's setup",
};

/** Destinations rather than settings: the rail groups these above Configure. */
export const GUILD_DESTINATIONS: GuildNavItem[] = [OVERVIEW_ITEM, AUDIT_ITEM, COPY_ITEM];

/**
 * Per-server settings. `overview` is separated because it is a destination
 * rather than a setting, and the rail groups the two differently.
 */
export const GUILD_SETTINGS: GuildNavItem[] = [
  { key: "modules", path: "/modules", label: "Modules & commands", icon: LayoutGrid, hint: "Enable or disable commands" },
  { key: "prefix", path: "/prefix", label: "Prefix", icon: Terminal, hint: "Text command trigger" },
  { key: "log", path: "/log", label: "Logging", icon: ScrollText, hint: "Send events to channels" },
  { key: "alias", path: "/alias", label: "Aliases", icon: Repeat2, hint: "Shortcuts to commands" },
  { key: "sticky", path: "/sticky", label: "Sticky messages", icon: Pin, hint: "Keep a message at the bottom" },
  { key: "autonick", path: "/autonick", label: "Autonick", icon: UserCog, hint: "Nickname rules on join" },
  { key: "statusrole", path: "/statusrole", label: "Status role", icon: ShieldCheck, hint: "Role from custom status" },
  { key: "slowmode", path: "/slowmode", label: "Adaptive slowmode", icon: Timer, hint: "Automatic rate limiting" },
];

export const GUILD_NAV: GuildNavItem[] = [...GUILD_DESTINATIONS, ...GUILD_SETTINGS];

/** Settings that have a status card on the overview, in display order. */
export const OVERVIEW_FEATURES = GUILD_SETTINGS.filter((i) => i.key !== "modules");

export function navItem(key: string): GuildNavItem | undefined {
  return GUILD_NAV.find((i) => i.key === key);
}

export function guildHref(guildId: string | null, path: string): string {
  const qs = guildId ? `?id=${guildId}` : "";
  return `/dashboard/guild${path}${qs}`;
}
