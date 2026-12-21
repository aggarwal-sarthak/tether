import { Settings, Shield, Wrench, Gamepad2, Info, type LucideIcon } from "lucide-react";

export interface ModuleCommand {
  name: string;
  desc: string;
}

export interface ModuleInfo {
  key: string;
  label: string;
  icon: LucideIcon;
  tagline: string;
  blurb: string;
  commands: ModuleCommand[];
}

/** Marketing copy for the five modules, shared by the home page explorer. */
export const MODULES: ModuleInfo[] = [
  {
    key: "admin",
    label: "Admin",
    icon: Settings,
    tagline: "Configure once, forget it.",
    blurb:
      "Sticky messages, auto-nicknames, status roles, and per-command permissions let you set your server's rules and have Tether enforce them.",
    commands: [
      { name: "sticky set", desc: "Pin a repeating message to a channel" },
      { name: "autonick", desc: "Rename members on join via template" },
      { name: "statusrole add", desc: "Auto-assign a role by status text" },
      { name: "prefix", desc: "Change the bot's command prefix" },
      { name: "alias add", desc: "Create a shortcut to any command" },
    ],
  },
  {
    key: "moderation",
    label: "Moderation",
    icon: Shield,
    tagline: "Moderation that stays out of the way.",
    blurb:
      "Ban, kick, purge, and lock channels in one command. Adaptive slowmode calms chat spam on its own, no babysitting required.",
    commands: [
      { name: "ban", desc: "Ban a member, with an optional reason" },
      { name: "purge", desc: "Bulk delete by count, bots, or images" },
      { name: "lock", desc: "Lock a channel from further messages" },
      { name: "slowmode auto", desc: "Adaptive slowmode based on activity" },
      { name: "warn", desc: "Record a warning against a member" },
    ],
  },
  {
    key: "utility",
    label: "Utility",
    icon: Wrench,
    tagline: "The everyday stuff, done well.",
    blurb:
      "Reminders, AFK status, server info, and AI chat summaries mean nobody has to scroll up 200 messages to catch up.",
    commands: [
      { name: "remind", desc: "Natural syntax reminders like 30m or 2h" },
      { name: "afk", desc: "Set an away status members will see" },
      { name: "summarize", desc: "AI summary of recent channel activity" },
      { name: "userinfo", desc: "Full member info in one embed" },
      { name: "poll", desc: "Run a quick reaction poll" },
    ],
  },
  {
    key: "valorant",
    label: "Valorant",
    icon: Gamepad2,
    tagline: "Stats your server actually wants.",
    blurb:
      "Real-time rank, match history, and store previews pulled straight from Riot's API. Link an account once, never re-enter it.",
    commands: [
      { name: "vaccount", desc: "Link, view, or unlink your Riot account" },
      { name: "vprofile", desc: "Rank, tier, RR, and season history" },
      { name: "vstats", desc: "K/D, ACS, ADR, headshot percentage" },
      { name: "vrank", desc: "Rank history graphed across every act" },
      { name: "vrr", desc: "RR gained or lost, graphed per match" },
      { name: "vmatch", desc: "Scoreboards from recent matches" },
      { name: "vmastery", desc: "Agent mastery levels and per-agent stats" },
      { name: "vaccolades", desc: "All-time aces, clutches, and match awards" },
      { name: "vleaderboard", desc: "Top ranked players and your position" },
      { name: "vpremier", desc: "Premier team record, roster, and points" },
      { name: "vpremierlb", desc: "Premier leaderboard for a region" },
      { name: "vstore", desc: "Today's featured skins and bundles" },
      { name: "vcrosshair", desc: "Preview a crosshair code on 9 backgrounds" },
      { name: "vesports", desc: "Upcoming and live VCT matches" },
      { name: "vstatus", desc: "Server maintenances and incidents" },
      { name: "vqueue", desc: "Which queues are open in a region" },
      { name: "vversion", desc: "Current game patch and build" },
    ],
  },
  {
    key: "information",
    label: "Information",
    icon: Info,
    tagline: "Answers, without leaving Discord.",
    blurb:
      "Latency, uptime, member counts, and a searchable help menu. Everything about the bot or your server, on demand.",
    commands: [
      { name: "help", desc: "Browse every command by category" },
      { name: "stats", desc: "Uptime, latency, memory, and shard info" },
      { name: "membercount", desc: "Total, human, and bot member counts" },
      { name: "ping", desc: "API and WebSocket latency" },
      { name: "serverinfo", desc: "Creation date, owner, boosts, roles" },
    ],
  },
];
