"use client";

import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { INVITE_URL, SUPPORT_INVITE_URL } from "../lib/api";

interface NavbarProps {
  active?: string;
  avatarUrl?: string | null;
}

const LINKS = [
  { key: "modules", href: "/#modules", label: "Modules" },
  { key: "commands", href: "/commands", label: "Commands" },
  { key: "tools", href: "/tools", label: "Tools" },
  { key: "dashboard", href: "/dashboard", label: "Dashboard" },
  { key: "changelog", href: "/changelog", label: "Changelog" },
  { key: "stats", href: "/#stats", label: "Stats" },
];

function NavLink({ href, label, isActive }: { href: string; label: string; isActive: boolean }) {
  return (
    <a href={href} className={`relative py-1 ${isActive ? "text-white" : "text-zinc-400 hover:text-white transition-colors"}`}>
      {label}
      <span className={`absolute left-0 -bottom-0.5 h-px bg-brand transition-all duration-200 ${isActive ? "w-full" : "w-0"}`} />
    </a>
  );
}

export default function Navbar({ active, avatarUrl }: NavbarProps) {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const isHome = active === "home";
  const close = () => setOpen(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <nav
      className={`fixed w-full top-0 z-50 backdrop-blur-xl border-b transition-colors duration-300 ${
        scrolled ? "bg-black/70 border-white/10 shadow-lg shadow-black/20" : "bg-black/10 border-transparent"
      }`}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-14">
          <a href="/" className="flex items-center gap-2">
            {avatarUrl ? (
              <img src={avatarUrl} alt="Tether" className="w-6 h-6 rounded object-cover" />
            ) : (
              <img src="/typhonbot.png" alt="Tether" className="w-6 h-6 object-contain" />
            )}
            <span className="text-[15px] font-semibold text-white">Tether</span>
          </a>

          <div className="hidden md:flex items-center gap-7 text-sm">
            {!isHome && <NavLink href="/" label="Home" isActive={active === "home"} />}
            {LINKS.map((link) => (
              <NavLink key={link.key} href={link.href} label={link.label} isActive={active === link.key} />
            ))}
          </div>

          <div className="hidden md:flex items-center gap-3">
            <a href={SUPPORT_INVITE_URL} className="text-sm text-zinc-400 hover:text-white transition-colors">
              Support
            </a>
            <a href={INVITE_URL} className="btn-primary px-4 py-1.5 text-sm">
              Add to Discord
            </a>
          </div>

          <button
            className="md:hidden text-zinc-400 hover:text-white transition-colors"
            onClick={() => setOpen(!open)}
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            aria-controls="mobile-menu"
          >
            {open ? <X className="w-5 h-5" aria-hidden="true" /> : <Menu className="w-5 h-5" aria-hidden="true" />}
          </button>
        </div>

        <div
          id="mobile-menu"
          className={`md:hidden grid transition-[grid-template-rows] duration-300 ease-out ${
            open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"
          }`}
        >
          <div className="overflow-hidden">
            <div className="border-t border-white/10 px-1 pt-3 pb-4 space-y-1">
              {!isHome && (
                <a href="/" className="block px-2 py-2 text-sm text-zinc-400 hover:text-white" onClick={close}>Home</a>
              )}
              {LINKS.map((link) => (
                <a
                  key={link.key}
                  href={link.href}
                  className={`block px-2 py-2 text-sm ${active === link.key ? "text-white" : "text-zinc-400 hover:text-white"}`}
                  onClick={close}
                >
                  {link.label}
                </a>
              ))}
              <a href={INVITE_URL} className="btn-primary block mt-2 px-4 py-2 text-sm text-center" onClick={close}>
                Add to Discord
              </a>
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}
