"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Menu, X, LogOut, ChevronsUpDown, ExternalLink, Search, Server } from "lucide-react";
import { Wordmark } from "./Navbar";
import Toaster from "./Toaster";
import CommandPalette, { type PaletteItem } from "./CommandPalette";
import { GUILD_SETTINGS, GUILD_DESTINATIONS, GUILD_NAV, guildHref, type GuildNavItem } from "../lib/dashboardNav";
import { usePaletteHotkey, usePaletteShortcutLabel } from "../lib/usePaletteHotkey";
import { cachedGuildList } from "../lib/guildCache";
import { SUPPORT_INVITE_URL } from "../lib/api";
import type { DashboardGuild, Session } from "../lib/types";

interface AppShellProps {
  guildId: string | null;
  guildName?: string | null;
  guildIconUrl?: string | null;
  /** Matches a GUILD_NAV key. */
  active: string;
  session: Session | null | undefined;
  onSignOut?: () => void;
  children: ReactNode;
}

function initials(name: string): string {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (words.length <= 1) return (words[0]?.[0] ?? "?").toUpperCase();
  return words.slice(0, 2).map((w) => w[0]).join("").toUpperCase();
}

/**
 * The dashboard is an application, not a marketing page. It gets a persistent
 * rail (server context + every setting, one click away) instead of a centred
 * column with a breadcrumb and a marketing footer.
 */
export default function AppShell({
  guildId,
  guildName,
  guildIconUrl,
  active,
  session,
  onSignOut,
  children,
}: AppShellProps) {
  const [navOpen, setNavOpen] = useState(false);
  const [otherGuilds, setOtherGuilds] = useState<DashboardGuild[]>([]);
  const drawerRef = useRef<HTMLElement>(null);
  const palette = usePaletteHotkey();
  const shortcut = usePaletteShortcutLabel();
  const activeItem = GUILD_NAV.find((i) => i.key === active);

  // Cached from the server list, so switching servers costs no request.
  useEffect(() => setOtherGuilds(cachedGuildList()), []);

  /*
   * Palette contents: every setting for the server you're in, plus every other
   * server you administrate. Jumping from "Logging on server A" to "Aliases on
   * server B" used to be five clicks through the rail and the server list.
   */
  const paletteItems: PaletteItem[] = [
    ...GUILD_NAV.map((item) => ({
      id: `nav-${item.key}`,
      label: item.label,
      hint: item.hint,
      group: "This server",
      icon: item.icon,
      href: guildHref(guildId, item.path),
      keywords: item.hint,
    })),
    ...otherGuilds
      .filter((g) => g.id !== guildId)
      .map((g) => ({
        id: `guild-${g.id}`,
        label: g.name,
        hint: "Switch to this server",
        group: "Servers",
        icon: Server,
        href: `/dashboard/guild?id=${g.id}`,
      })),
  ];

  useEffect(() => {
    if (!navOpen) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setNavOpen(false);
    window.addEventListener("keydown", onKey);
    // The drawer overlays the page; don't let the page scroll behind it.
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [navOpen]);

  /*
   * A closed drawer is only translated off-screen, so its links stay in the tab
   * order - a keyboard user would tab through ten invisible controls. `inert`
   * removes the whole subtree from focus and the a11y tree.
   *
   * Set imperatively because React 18 has no `inert` prop: it drops the
   * attribute and warns, leaving the leak in place. React 19 supports it
   * directly, at which point this can become a plain `inert={!navOpen}`.
   */
  useEffect(() => {
    const node = drawerRef.current;
    if (!node) return;
    if (navOpen) node.removeAttribute("inert");
    else node.setAttribute("inert", "");
  }, [navOpen]);

  /** One rail row. Shared so Overview and the settings group can't drift apart. */
  const railLink = (item: GuildNavItem) => {
    const isActive = item.key === active;
    return (
      <Link prefetch={false}
        href={guildHref(guildId, item.path)}
        aria-current={isActive ? "page" : undefined}
        onClick={() => setNavOpen(false)}
        className={`group relative flex min-h-11 items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors duration-fast ease-out lg:min-h-0 ${
          isActive ? "bg-surface-2 text-ink" : "text-ink-2 hover:bg-surface-1 hover:text-ink"
        }`}
      >
        {/* Active marker sits in the gutter so labels stay aligned whether or
            not a row is selected. */}
        <span
          className={`absolute left-0 top-1/2 h-4 w-0.5 -translate-y-1/2 rounded-r-full bg-brand transition-opacity duration-fast ${
            isActive ? "opacity-100" : "opacity-0"
          }`}
          aria-hidden="true"
        />
        <item.icon
          className={`h-4 w-4 shrink-0 ${isActive ? "text-brand" : "text-ink-3 group-hover:text-ink-2"}`}
          strokeWidth={2}
          aria-hidden="true"
        />
        <span className="truncate">{item.label}</span>
      </Link>
    );
  };

  const rail = (
    <div className="flex h-full flex-col">
      <div className="flex h-14 shrink-0 items-center justify-between border-b border-line px-4">
        <Link prefetch={false} href="/" className="rounded-md">
          <Wordmark />
          <span className="sr-only">Tether home</span>
        </Link>
        <button
          onClick={() => setNavOpen(false)}
          className="-mr-2 inline-flex h-9 w-9 items-center justify-center rounded-lg text-ink-2 hover:bg-surface-2 hover:text-ink lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {/* Server context: which server am I editing, and how do I leave it. */}
      <div className="shrink-0 border-b border-line p-3">
        <Link prefetch={false}
          href="/dashboard"
          className="group flex w-full items-center gap-2.5 rounded-lg border border-line bg-surface-1 p-2.5 text-left transition-colors duration-fast ease-out hover:border-line-strong hover:bg-surface-2"
        >
          {guildIconUrl ? (
            <img src={guildIconUrl} alt="" width={32} height={32} className="h-8 w-8 shrink-0 rounded-lg object-cover" />
          ) : (
            <span
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-surface-3 font-display text-xs font-bold text-ink-2"
              aria-hidden="true"
            >
              {guildName ? initials(guildName) : "-"}
            </span>
          )}
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium text-ink">{guildName || "Select a server"}</span>
            <span className="block text-[11px] text-ink-3">Switch server</span>
          </span>
          <ChevronsUpDown className="h-3.5 w-3.5 shrink-0 text-ink-3 transition-colors group-hover:text-ink-2" aria-hidden="true" />
        </Link>
      </div>

      {/* Visible trigger: a keyboard-only shortcut nobody discovers isn't a
          feature. The kbd hint teaches the binding in place. */}
      <div className="shrink-0 px-3 pt-3">
        <button
          onClick={() => palette.setOpen(true)}
          className="flex w-full items-center gap-2.5 rounded-lg border border-line bg-surface-1 px-2.5 py-2 text-left text-[13px] text-ink-3 transition-colors duration-fast ease-out hover:border-line-strong hover:bg-surface-2 hover:text-ink-2"
        >
          <Search className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span className="flex-1">Jump to…</span>
          <kbd className="kbd">{shortcut}</kbd>
        </button>
      </div>

      <nav className="min-h-0 flex-1 overflow-y-auto p-3" aria-label="Server settings">
        <ul className="space-y-0.5">
          {GUILD_DESTINATIONS.map((item) => (
            <li key={item.key}>{railLink(item)}</li>
          ))}
        </ul>

        <p className="mb-2 mt-4 px-2 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">Configure</p>
        <ul className="space-y-0.5">
          {GUILD_SETTINGS.map((item) => (
            <li key={item.key}>{railLink(item)}</li>
          ))}
        </ul>
      </nav>

      <div className="shrink-0 border-t border-line p-3">
        <a
          href={SUPPORT_INVITE_URL}
          className="mb-1 flex items-center gap-2 rounded-lg px-2.5 py-2 text-[13px] text-ink-2 transition-colors hover:bg-surface-1 hover:text-ink"
        >
          <ExternalLink className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          Get help
        </a>
        {session?.user && (
          <div className="flex items-center gap-2.5 rounded-lg px-2.5 py-2">
            {session.user.avatar_url ? (
              <img src={session.user.avatar_url} alt="" width={24} height={24} className="h-6 w-6 shrink-0 rounded-full object-cover" />
            ) : (
              <span className="h-6 w-6 shrink-0 rounded-full bg-surface-3" aria-hidden="true" />
            )}
            <span className="min-w-0 flex-1 truncate text-[13px] text-ink-2">{session.user.username}</span>
            {onSignOut && (
              <button
                onClick={onSignOut}
                className="-mr-1 shrink-0 rounded p-1.5 text-ink-3 transition-colors hover:bg-surface-2 hover:text-danger"
                aria-label="Sign out"
                title="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15rem_1fr]">
      {/* Desktop rail */}
      <aside className="sticky top-0 hidden h-screen border-r border-line bg-surface lg:block">{rail}</aside>

      {/* Mobile drawer */}
      <div className={`lg:hidden ${navOpen ? "" : "pointer-events-none"}`}>
        <div
          className={`fixed inset-0 z-[60] bg-black/60 transition-opacity duration-200 ${navOpen ? "opacity-100" : "opacity-0"}`}
          onClick={() => setNavOpen(false)}
          aria-hidden="true"
        />
        <aside
          ref={drawerRef}
          className={`fixed inset-y-0 left-0 z-[70] w-[17rem] max-w-[85vw] border-r border-line bg-surface transition-transform duration-300 ease-out ${
            navOpen ? "translate-x-0" : "-translate-x-full"
          }`}
          aria-hidden={!navOpen}
        >
          {rail}
        </aside>
      </div>

      <div className="flex min-w-0 flex-col">
        {/* Mobile top bar. On desktop the rail already provides all of this. */}
        <div className="sticky top-0 z-40 flex h-14 items-center gap-3 border-b border-line bg-surface/90 px-4 backdrop-blur-md lg:hidden">
          <button
            onClick={() => setNavOpen(true)}
            className="-ml-2 inline-flex h-11 w-11 items-center justify-center rounded-lg text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink"
            aria-label="Open navigation"
            aria-expanded={navOpen}
          >
            <Menu className="h-5 w-5" aria-hidden="true" />
          </button>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-ink">{activeItem?.label ?? "Dashboard"}</p>
            {guildName && <p className="truncate text-[11px] text-ink-3">{guildName}</p>}
          </div>
          <button
            onClick={() => palette.setOpen(true)}
            className="-mr-2 inline-flex h-11 w-11 items-center justify-center rounded-lg text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink"
            aria-label="Search settings and servers"
          >
            <Search className="h-[18px] w-[18px]" aria-hidden="true" />
          </button>
        </div>

        <main id="main" className="min-w-0 flex-1">
          {children}
        </main>
      </div>

      <CommandPalette
        items={paletteItems}
        open={palette.open}
        onClose={palette.close}
        placeholder="Jump to a setting or server…"
      />
      <Toaster />
    </div>
  );
}
