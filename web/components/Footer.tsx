import Link from "next/link";
import { Wordmark } from "./Navbar";
import { INVITE_URL, SUPPORT_INVITE_URL, VOTE_URL } from "../lib/api";

const GROUPS = [
  {
    heading: "Product",
    links: [
      { label: "Commands", href: "/commands" },
      { label: "Free tools", href: "/tools" },
      { label: "Dashboard", href: "/dashboard" },
      { label: "Changelog", href: "/changelog" },
    ],
  },
  {
    heading: "Community",
    links: [
      { label: "Add to Discord", href: INVITE_URL },
      { label: "Support server", href: SUPPORT_INVITE_URL },
      { label: "Vote on Top.gg", href: VOTE_URL },
    ],
  },
  {
    heading: "Legal",
    links: [
      { label: "Privacy", href: "/privacy" },
      { label: "Terms", href: "/terms" },
    ],
  },
];

export default function Footer() {
  return (
    <footer className="rule mt-auto">
      <div className="shell py-14">
        <div className="grid gap-10 sm:grid-cols-2 md:grid-cols-[1.6fr_repeat(3,1fr)]">
          <div>
            <Wordmark />
            <p className="mt-3 max-w-xs text-sm text-ink-2">
              Moderation, utility, and Valorant stats in one Discord bot. Free, with no premium tier.
            </p>
          </div>

          {GROUPS.map((group) => (
            <nav key={group.heading} aria-label={group.heading}>
              <h2 className="mb-3 font-sans text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">{group.heading}</h2>
              <ul className="space-y-2.5 text-sm">
                {group.links.map((link) => {
                  const cls = "rounded-sm text-ink-2 transition-colors hover:text-ink";
                  return (
                    <li key={link.label}>
                      {link.href.startsWith("/") ? (
                        <Link prefetch={false} href={link.href} className={cls}>
                          {link.label}
                        </Link>
                      ) : (
                        <a href={link.href} className={cls}>
                          {link.label}
                        </a>
                      )}
                    </li>
                  );
                })}
              </ul>
            </nav>
          ))}
        </div>

        <p className="mt-12 border-t border-line-soft pt-6 text-sm text-ink-3">
          © 2024-2026 Tether. Not affiliated with Discord or Riot Games.
        </p>
      </div>
    </footer>
  );
}
