import Link from "next/link";
import { ArrowRight } from "lucide-react";
import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import Cmd from "../../components/Cmd";
import { pageMetadata } from "../../lib/metadata";
import { TOOLS } from "../../lib/tools";
import { INVITE_URL } from "../../lib/api";

export const metadata = pageMetadata(
  "Free Tools",
  "Color preview, calculator, QR generator, and dictionary. Free tools mirroring Tether's real commands, no Discord bot required.",
  "/tools"
);

export default function ToolsPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar active="tools" />
      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="max-w-2xl">
            <p className="eyebrow mb-3">Free tools</p>
            <h1 className="h-page">Same tools, no bot required.</h1>
            <p className="lede mt-3">
              Each one runs entirely in your browser and mirrors a real Tether command. Nothing you type is
              sent anywhere.
            </p>
          </div>

          <ul className="mt-10 grid gap-3 sm:grid-cols-2">
            {TOOLS.map((tool) => (
              <li key={tool.href}>
                <Link prefetch={false} href={tool.href} className="card-link group flex h-full flex-col p-5">
                  <span className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg border border-line bg-surface-2">
                    <tool.icon className="h-5 w-5 text-brand" strokeWidth={2} aria-hidden="true" />
                  </span>
                  <h2 className="font-display text-lg font-bold text-ink">{tool.name}</h2>
                  <p className="mt-1.5 flex-1 text-sm leading-relaxed text-ink-2">{tool.desc}</p>
                  <span className="mt-4 flex items-center justify-between gap-3">
                    <Cmd name={tool.cmd} />
                    <span className="inline-flex items-center gap-1 text-[13px] font-medium text-brand">
                      Open
                      <ArrowRight
                        className="h-3.5 w-3.5 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                        aria-hidden="true"
                      />
                    </span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>

          <div className="card mt-10 flex flex-col items-start gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-lg font-bold text-ink">Want these inside Discord?</h2>
              <p className="mt-1 text-sm text-ink-2">All four ship with the bot, plus a hundred more commands.</p>
            </div>
            <a href={INVITE_URL} className="btn-primary btn-md shrink-0">
              Add to Discord
            </a>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
