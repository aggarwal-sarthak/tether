"use client";

import { useEffect, useState } from "react";
import { BookOpen, FileText, Gauge, Home, Rss, Shield, Terminal, Wrench } from "lucide-react";
import CommandPalette, { type PaletteItem } from "./CommandPalette";
import { usePaletteHotkey, usePaletteShortcutLabel } from "../lib/usePaletteHotkey";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { TOOLS } from "../lib/tools";
import { categoryMeta } from "../lib/categories";
import type { CatalogCommand } from "../lib/types";

const PAGES: PaletteItem[] = [
  { id: "p-home", label: "Home", group: "Pages", icon: Home, href: "/" },
  { id: "p-commands", label: "Commands", hint: "Full command reference", group: "Pages", icon: Terminal, href: "/commands" },
  { id: "p-tools", label: "Free tools", hint: "Run commands in your browser", group: "Pages", icon: Wrench, href: "/tools" },
  { id: "p-dash", label: "Dashboard", hint: "Configure your servers", group: "Pages", icon: Gauge, href: "/dashboard" },
  { id: "p-changelog", label: "Changelog", hint: "Recent updates", group: "Pages", icon: Rss, href: "/changelog" },
  { id: "p-privacy", label: "Privacy Policy", group: "Pages", icon: Shield, href: "/privacy" },
  { id: "p-terms", label: "Terms of Service", group: "Pages", icon: FileText, href: "/terms" },
];

const TOOL_ITEMS: PaletteItem[] = TOOLS.map((t) => ({
  id: `t-${t.cmd}`,
  label: t.name,
  hint: `/${t.cmd}`,
  group: "Tools",
  icon: t.icon,
  href: t.href,
  keywords: `${t.cmd} ${t.desc}`,
}));

/**
 * Site-wide search. With 116 commands, "what's the command for X" is the most
 * common question this site answers - the palette makes it two keystrokes from
 * any page instead of a trip to /commands and a scroll.
 *
 * The catalogue is fetched on first open, never on page load, so the shortcut
 * costs nothing until someone uses it.
 */
export default function SitePalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [commands, setCommands] = useState<CatalogCommand[] | null>(null);
  const [tried, setTried] = useState(false);

  useEffect(() => {
    if (!open || tried) return;
    setTried(true);
    fetch(`${API_BASE}/commands`, API_FETCH_OPTIONS)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setCommands)
      .catch(() => setCommands([]));
  }, [open, tried]);

  const commandItems: PaletteItem[] = (commands ?? []).map((c) => {
    const meta = categoryMeta(c.category);
    return {
      id: `c-${c.name}`,
      label: `/${c.name}`,
      hint: c.description || meta.label,
      group: "Commands",
      icon: meta.icon,
      // Deep-links the reference with the term prefilled.
      href: `/commands?q=${encodeURIComponent(c.name)}`,
      keywords: `${c.name} ${c.description ?? ""} ${(c.subcommands ?? []).join(" ")} ${meta.label}`,
    };
  });

  return (
    <CommandPalette
      items={[...PAGES, ...TOOL_ITEMS, ...commandItems]}
      open={open}
      onClose={onClose}
      placeholder="Search commands, tools, and pages…"
    />
  );
}

export { usePaletteHotkey, usePaletteShortcutLabel };
