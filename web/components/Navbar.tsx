"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Menu, X, Search } from "lucide-react";
import SitePalette from "./SitePalette";
import { usePaletteHotkey, usePaletteShortcutLabel } from "../lib/usePaletteHotkey";
import { INVITE_URL, SUPPORT_INVITE_URL } from "../lib/api";

interface NavbarProps {
  active?: string;
}

const LINKS = [
  { key: "commands", href: "/commands", label: "Commands" },
  { key: "tools", href: "/tools", label: "Tools" },
  { key: "dashboard", href: "/dashboard", label: "Dashboard" },
  { key: "changelog", href: "/changelog", label: "Changelog" },
];

/** Same-page anchors: only rendered on the page they actually point into. */
const HOME_ANCHORS = [
  { key: "modules", href: "/#modules", label: "Modules" },
  { key: "stats", href: "/#stats", label: "Status" },
];

export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <img src="/typhonbot.png" alt="" width={24} height={24} className="h-6 w-6 rounded object-contain" />
      <span className="font-display text-[15px] font-bold tracking-tight text-ink">Tether</span>
    </span>
  );
}

export default function Navbar({ active }: NavbarProps) {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const palette = usePaletteHotkey();
  const shortcut = usePaletteShortcutLabel();
  const isHome = active === "home";
  const links = isHome ? [...LINKS, ...HOME_ANCHORS] : [{ key: "home", href: "/", label: "Home" }, ...LINKS];

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header
      className={`fixed top-0 z-50 w-full border-b transition-colors duration-300 ease-out ${
        scrolled || open ? "border-line bg-surface/85 backdrop-blur-md" : "border-transparent bg-transparent"
      }`}
    >
      <div className="shell">
        <div className="flex h-14 items-center justify-between gap-2 sm:gap-4">
          <Link prefetch={false} href="/" className="shrink-0 rounded-md" aria-current={isHome ? "page" : undefined}>
            <Wordmark />
            <span className="sr-only">Tether home</span>
          </Link>

          <nav className="hidden items-center gap-1 lg:flex" aria-label="Main">
            {links.map((link) => {
              const isActive = active === link.key;
              return (
                <Link prefetch={false}
                  key={link.key}
                  href={link.href}
                  aria-current={isActive ? "page" : undefined}
                  className={`rounded-lg px-3 py-1.5 text-sm transition-colors duration-fast ease-out ${
                    isActive ? "bg-surface-2 text-ink" : "text-ink-2 hover:bg-surface-1 hover:text-ink"
                  }`}
                >
                  {link.label}
                </Link>
              );
            })}
          </nav>

          <div className="hidden shrink-0 items-center gap-2 lg:flex">
            <button
              onClick={() => palette.setOpen(true)}
              className="flex h-9 items-center gap-2 rounded-lg border border-line bg-surface-1 pl-2.5 pr-2 text-[13px] text-ink-3 transition-colors duration-fast ease-out hover:border-line-strong hover:bg-surface-2 hover:text-ink-2"
              aria-label="Search commands, tools, and pages"
            >
              <Search className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Search</span>
              <kbd className="kbd">{shortcut}</kbd>
            </button>
            <a href={SUPPORT_INVITE_URL} className="btn-ghost btn-sm">
              Support
            </a>
            <a href={INVITE_URL} className="btn-primary btn-sm">
              Add to Discord
            </a>
          </div>

          <button
            className="inline-flex h-11 w-11 items-center justify-center rounded-lg text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink lg:hidden"
            onClick={() => palette.setOpen(true)}
            aria-label="Search commands, tools, and pages"
          >
            <Search className="h-[18px] w-[18px]" aria-hidden="true" />
          </button>

          <button
            className="-mr-2 inline-flex h-11 w-11 items-center justify-center rounded-lg text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink lg:hidden"
            onClick={() => setOpen(!open)}
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            aria-controls="site-menu"
          >
            {open ? <X className="h-5 w-5" aria-hidden="true" /> : <Menu className="h-5 w-5" aria-hidden="true" />}
          </button>
        </div>

        {/* grid-rows 0fr->1fr animates to the content's natural height without
            hard-coding one, so the sheet fits whatever links it holds. */}
        <div
          id="site-menu"
          className={`grid transition-[grid-template-rows] duration-300 ease-out lg:hidden ${
            open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"
          }`}
        >
          <div className="overflow-hidden">
            <nav className="space-y-1 border-t border-line py-3" aria-label="Main">
              {links.map((link) => {
                const isActive = active === link.key;
                return (
                  <Link prefetch={false}
                    key={link.key}
                    href={link.href}
                    aria-current={isActive ? "page" : undefined}
                    onClick={() => setOpen(false)}
                    className={`flex h-11 items-center rounded-lg px-3 text-sm transition-colors ${
                      isActive ? "bg-surface-2 font-medium text-ink" : "text-ink-2 hover:bg-surface-1 hover:text-ink"
                    }`}
                  >
                    {link.label}
                  </Link>
                );
              })}
              <div className="grid grid-cols-2 gap-2 pt-2">
                <a href={SUPPORT_INVITE_URL} onClick={() => setOpen(false)} className="btn-secondary btn-md">
                  Support
                </a>
                <a href={INVITE_URL} onClick={() => setOpen(false)} className="btn-primary btn-md">
                  Add to Discord
                </a>
              </div>
            </nav>
          </div>
        </div>
      </div>

      <SitePalette open={palette.open} onClose={palette.close} />
    </header>
  );
}
