import Link from "next/link";
import type { Metadata } from "next";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import Cmd from "../components/Cmd";

export const metadata: Metadata = {
  title: "Page Not Found - Tether",
  robots: { index: false, follow: false },
};

const LINKS = [
  { href: "/commands", label: "Commands", desc: "Every command, searchable" },
  { href: "/tools", label: "Free tools", desc: "Four commands in your browser" },
  { href: "/dashboard", label: "Dashboard", desc: "Configure your servers" },
  { href: "/changelog", label: "Changelog", desc: "What shipped recently" },
];

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main id="main" className="flex flex-1 items-center">
        <div className="shell py-20">
          <div className="mx-auto max-w-lg">
            <p className="font-mono text-[13px] text-brand">404</p>
            <h1 className="h-page mt-3">This page wandered off.</h1>
            <p className="lede mt-3">
              The link may be out of date. Try one of these, or run <Cmd name="help" /> in Discord.
            </p>

            {/* A 404 that only offers "go home" makes the reader start over.
                Offer the actual destinations instead. */}
            <ul className="mt-8 space-y-2">
              {LINKS.map((l) => (
                <li key={l.href}>
                  <Link prefetch={false} href={l.href} className="card-link flex items-baseline gap-3 p-3.5">
                    <span className="font-medium text-ink">{l.label}</span>
                    <span className="text-[13px] text-ink-3">{l.desc}</span>
                  </Link>
                </li>
              ))}
            </ul>

            <Link prefetch={false} href="/" className="btn-ghost btn-sm mt-6 -ml-3.5">
              &larr; Back to home
            </Link>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
