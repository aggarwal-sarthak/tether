import {
  LayoutGrid,
  Terminal,
  ScrollText,
  Repeat2,
  Pin,
  UserCog,
  ShieldCheck,
  Timer,
  type LucideIcon,
} from "lucide-react";

export interface GuildNavItem {
  key: string;
  /** Appended to /dashboard/guild — empty string is the overview page. */
  path: string;
  label: string;
  icon: LucideIcon;
  /** Shown under the label in the rail on wide screens. */
  hint: string;
}

/**
 * Every per-server setting, in one list. Previously these were reachable only
 * by going back to the overview and finding the matching command's "Configure"
 * link — three clicks to move between two sibling settings pages.
 */
export const GUILD_NAV: GuildNavItem[] = [
  { key: "overview", path: "", label: "Modules", icon: LayoutGrid, hint: "Enable commands" },
  { key: "prefix", path: "/prefix", label: "Prefix", icon: Terminal, hint: "Text command trigger" },
  { key: "log", path: "/log", label: "Logging", icon: ScrollText, hint: "Event channels" },
  { key: "alias", path: "/alias", label: "Aliases", icon: Repeat2, hint: "Command shortcuts" },
  { key: "sticky", path: "/sticky", label: "Sticky messages", icon: Pin, hint: "Pinned to channel" },
  { key: "autonick", path: "/autonick", label: "Autonick", icon: UserCog, hint: "Nickname rules" },
  { key: "statusrole", path: "/statusrole", label: "Status role", icon: ShieldCheck, hint: "Role from status" },
  { key: "slowmode", path: "/slowmode", label: "Adaptive slowmode", icon: Timer, hint: "Auto rate limit" },
];

export function guildHref(guildId: string | null, path: string): string {
  const qs = guildId ? `?id=${guildId}` : "";
  return `/dashboard/guild${path}${qs}`;
}
