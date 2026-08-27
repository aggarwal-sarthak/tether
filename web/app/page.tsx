"use client";

import { useEffect, useState } from "react";
import { ArrowRight, Plus } from "lucide-react";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import Reveal from "../components/Reveal";
import StatCounter from "../components/StatCounter";
import DiscordPreview from "../components/DiscordPreview";
import ModuleExplorer from "../components/ModuleExplorer";
import LatestUpdate from "../components/LatestUpdate";
import SupportWidget from "../components/SupportWidget";
import Cmd from "../components/Cmd";
import { API_BASE, API_FETCH_OPTIONS, INVITE_URL, DISCORD_CLIENT_ID, SUPPORT_INVITE_URL, VOTE_URL } from "../lib/api";
import { useFavicon } from "../lib/useFavicon";
import { TOOLS } from "../lib/tools";
import type { Stats, UpdateEntry } from "../lib/types";

const LISTED_ON = [
  { name: "top.gg", url: `https://top.gg/bot/${DISCORD_CLIENT_ID}` },
  { name: "discord.bots.gg", url: `https://discord.bots.gg/bots/${DISCORD_CLIENT_ID}` },
  { name: "botlist.me", url: `https://botlist.me/bots/${DISCORD_CLIENT_ID}` },
  { name: "discordbotlist.com", url: `https://discordbotlist.com/bots/${DISCORD_CLIENT_ID}` },
  { name: "discords.com", url: `https://discords.com/bots/bot/${DISCORD_CLIENT_ID}` },
  { name: "discordforge.org", url: `https://discordforge.org/bot/${DISCORD_CLIENT_ID}` },
];

const FAQ = [
  { q: "Is Tether free?", a: "Yes, completely. Every command is free, with no premium tier and no paywalled features." },
  {
    q: "What permissions does it need?",
    a: "Only what each command requires. Every command's exact permission requirements are listed on the commands page, and you can disable any command you'd rather it not have.",
  },
  {
    q: "Can I disable features I don't use?",
    a: "Yes. Every module, and every individual command inside it, can be toggled off per server from the dashboard.",
  },
  {
    q: "Is my server's data safe?",
    a: "Tether only stores what its enabled features need — a custom prefix, your reminders, sticky message text. Message content is never stored.",
  },
];

const STEPS = [
  { n: "01", title: "Add to Discord", desc: "Pick your server and approve the permissions. Takes about ten seconds." },
  { n: "02", title: "Turn off what you don't need", desc: "Open the dashboard and disable any module or command, per server." },
  { n: "03", title: "Run /help", desc: "Every command, grouped by module, searchable from inside Discord." },
];

export default function Home() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [update, setUpdate] = useState<UpdateEntry | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/stats`, API_FETCH_OPTIONS)
      .then((r) => r.json())
      .then(setStats)
      .catch(() => {});

    fetch(`${API_BASE}/updatelog`, API_FETCH_OPTIONS)
      .then((r) => (r.ok ? r.json() : null))
      .then(setUpdate)
      .catch(() => {});
  }, []);

  useFavicon(stats?.avatar_url);

  const members =
    stats?.members == null
      ? "—"
      : stats.members >= 1000
        ? `${(stats.members / 1000).toFixed(1)}K`
        : stats.members.toLocaleString();

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar active="home" />

      <main id="main" className="flex-1">
        {/* ── Hero ─────────────────────────────────────────────────────── */}
        <section className="shell pb-16 pt-28 sm:pb-24 sm:pt-36">
          <div className="grid items-center gap-12 lg:grid-cols-[1.05fr_0.95fr] lg:gap-16">
            <div>
              <p className="eyebrow mb-5">
                <span className="relative flex h-1.5 w-1.5">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand opacity-75" />
                  <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-brand" />
                </span>
                Free forever · No premium tier
              </p>

              <h1 className="h-display text-balance">
                Every Discord tool
                <br />
                your server needs.
              </h1>

              <p className="lede mt-5 max-w-lg">
                Moderation, admin, utility, and Valorant stats in one bot — then turn off everything you
                don&apos;t use. No bloat, no upsells.
              </p>

              <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
                <a href={INVITE_URL} className="btn-primary btn-lg w-full sm:w-auto">
                  <svg className="h-[18px] w-[18px]" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028 14.09 14.09 0 0 0 1.226-1.994.076.076 0 0 0-.041-.106 13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128c.126-.094.252-.192.372-.291a.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.099.246.198.373.292a.077.077 0 0 1-.006.127 12.3 12.3 0 0 1-1.873.892.076.076 0 0 0-.04.106c.36.698.772 1.363 1.225 1.993a.076.076 0 0 0 .084.029 19.84 19.84 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.548-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.955 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z" />
                  </svg>
                  Add to Discord
                </a>
                <a href="/commands" className="btn-secondary btn-lg w-full sm:w-auto">
                  Browse {stats?.commands != null ? `${stats.commands} commands` : "commands"}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </a>
              </div>
            </div>

            <DiscordPreview stats={stats} />
          </div>
        </section>

        {/* ── Live status bar ──────────────────────────────────────────────
            A bot's most urgent question is "is it up right now?", so the
            numbers read as a status line, not decorative stat cards. */}
        <section id="stats" className="rule scroll-mt-24">
          <div className="shell py-5">
            <dl className="grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-4">
              <div className="flex items-center gap-2.5">
                <span className="relative flex h-2 w-2 shrink-0" aria-hidden="true">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok opacity-60" />
                  <span className="relative inline-flex h-2 w-2 rounded-full bg-ok" />
                </span>
                <div className="min-w-0">
                  <dd className="font-display text-lg font-bold leading-tight text-ink">Operational</dd>
                  <dt className="text-xs text-ink-3">Live status</dt>
                </div>
              </div>
              {[
                { label: "Servers", node: <StatCounter value={stats?.guilds ?? null} /> },
                { label: "Members", node: members },
                { label: "Response time", node: stats?.latency_ms != null ? `${stats.latency_ms}ms` : "—" },
              ].map((s) => (
                <div key={s.label} className="min-w-0">
                  <dd className="font-display text-lg font-bold leading-tight tabular-nums text-ink">{s.node}</dd>
                  <dt className="text-xs text-ink-3">{s.label}</dt>
                </div>
              ))}
            </dl>
          </div>
        </section>

        {/* ── Modules ──────────────────────────────────────────────────── */}
        <section id="modules" className="rule scroll-mt-24">
          <div className="shell section">
            <Reveal className="mb-10 max-w-2xl">
              <p className="eyebrow mb-3">Modules</p>
              <h2 className="h-section">Five modules. Every one optional.</h2>
              <p className="lede mt-3">
                Nothing is bundled in that you can&apos;t switch off. Pick a module to see what it adds.
              </p>
            </Reveal>
            <Reveal delay={60}>
              <ModuleExplorer />
            </Reveal>
          </div>
        </section>

        {/* ── Tools ────────────────────────────────────────────────────── */}
        <section className="rule">
          <div className="shell section-sm">
            <Reveal className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div className="max-w-xl">
                <p className="eyebrow mb-3">Free tools</p>
                <h2 className="h-section">Try four commands right now.</h2>
                <p className="lede mt-3">
                  These run in your browser, no bot required — the same behaviour they have in Discord.
                </p>
              </div>
              <a href="/tools" className="btn-secondary btn-md">
                All tools
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </a>
            </Reveal>

            <Reveal delay={60}>
              <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {TOOLS.map((tool) => (
                  <li key={tool.href}>
                    <a href={tool.href} className="card-link group flex h-full flex-col p-4">
                      <span className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg border border-line bg-surface-2">
                        <tool.icon className="h-4 w-4 text-brand" strokeWidth={2} aria-hidden="true" />
                      </span>
                      <span className="font-medium text-ink">{tool.name}</span>
                      <span className="mt-1 flex-1 text-[13px] leading-relaxed text-ink-2">{tool.desc}</span>
                      <span className="mt-3">
                        <Cmd name={tool.cmd} />
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
            </Reveal>
          </div>
        </section>

        <LatestUpdate update={update} />

        {/* ── How it works ─────────────────────────────────────────────── */}
        <section className="rule">
          <div className="shell section-sm">
            <Reveal className="mb-10 max-w-xl">
              <p className="eyebrow mb-3">Getting started</p>
              <h2 className="h-section">Three steps, then forget about it.</h2>
            </Reveal>
            <ol className="grid gap-6 sm:grid-cols-3 sm:gap-8">
              {STEPS.map((s, i) => (
                <Reveal as="li" key={s.n} delay={i * 70}>
                  <span className="font-mono text-[13px] text-brand">{s.n}</span>
                  <h3 className="mt-2 font-display text-lg font-bold text-ink">{s.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-ink-2">{s.desc}</p>
                </Reveal>
              ))}
            </ol>
          </div>
        </section>

        {/* ── Listed on ────────────────────────────────────────────────── */}
        <section className="rule">
          <div className="shell py-10">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-3">
              <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">Listed on</span>
              <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 text-[13px]">
                {LISTED_ON.map((l) => (
                  <li key={l.name}>
                    <a
                      href={l.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="rounded-sm text-ink-3 transition-colors hover:text-ink"
                    >
                      {l.name}
                    </a>
                  </li>
                ))}
              </ul>
              <a href={VOTE_URL} className="btn-ghost btn-sm ml-auto text-brand hover:text-brand-light">
                Vote for perks
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </div>
          </div>
        </section>

        {/* ── FAQ ──────────────────────────────────────────────────────── */}
        <section className="rule">
          <div className="shell section-sm">
            <div className="grid gap-10 md:grid-cols-[18rem_1fr] md:gap-16">
              <Reveal>
                <p className="eyebrow mb-3">FAQ</p>
                <h2 className="h-section">Before you add it</h2>
                <p className="mt-3 text-sm text-ink-2">
                  Still unsure?{" "}
                  <a href={SUPPORT_INVITE_URL} className="text-brand hover:underline">
                    Ask in the support server
                  </a>
                  .
                </p>
              </Reveal>

              <Reveal delay={60} className="divide-y divide-line-soft border-y border-line-soft">
                {FAQ.map((item) => (
                  <details key={item.q} className="group">
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-4 text-[15px] font-medium text-ink transition-colors hover:text-brand">
                      {item.q}
                      <Plus
                        className="h-4 w-4 shrink-0 text-ink-3 transition-transform duration-200 ease-out group-open:rotate-45"
                        aria-hidden="true"
                      />
                    </summary>
                    <p className="pb-4 pr-8 text-sm leading-relaxed text-ink-2">{item.a}</p>
                  </details>
                ))}
              </Reveal>
            </div>
          </div>
        </section>

        {/* ── CTA ──────────────────────────────────────────────────────── */}
        <section className="rule">
          <div className="shell section-sm">
            <Reveal className="card flex flex-col items-center gap-6 p-8 text-center sm:p-12">
              <div className="max-w-lg">
                <h2 className="h-section">Ready to wire up your server?</h2>
                <p className="lede mt-3">
                  Add Tether, run <Cmd name="help" />, and turn off anything you don&apos;t want.
                </p>
              </div>
              <div className="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
                <a href={INVITE_URL} className="btn-primary btn-lg">Add to Discord</a>
                <a href={SUPPORT_INVITE_URL} className="btn-secondary btn-lg">Join the support server</a>
              </div>
              <SupportWidget />
            </Reveal>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
