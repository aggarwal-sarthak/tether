"use client";

import { useEffect, useState } from "react";
import { Palette, Calculator, QrCode, BookOpenText } from "lucide-react";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import Reveal from "../components/Reveal";
import StatCounter from "../components/StatCounter";
import DiscordPreview from "../components/DiscordPreview";
import CommandPalette from "../components/CommandPalette";
import LatestUpdate from "../components/LatestUpdate";
import SupportWidget from "../components/SupportWidget";
import { API_BASE, API_FETCH_OPTIONS, INVITE_URL } from "../lib/api";

const TOOLS = [
  { href: "/color", icon: Palette, label: "Color Preview" },
  { href: "/calc", icon: Calculator, label: "Calculator" },
  { href: "/qr", icon: QrCode, label: "QR Generator" },
  { href: "/define", icon: BookOpenText, label: "Dictionary" },
];

const VERIFIED_BY = [
  { name: "top.gg", url: "https://top.gg/bot/756052319417925633" },
  { name: "discord.bots.gg", url: "https://discord.bots.gg/bots/756052319417925633" },
  { name: "botlist.me", url: "https://botlist.me/bots/756052319417925633" },
  { name: "discordbotlist.com", url: "https://discordbotlist.com/bots/756052319417925633" },
  { name: "cybralist.com", url: "https://cybralist.com/bots/756052319417925633" },
  { name: "discords.com", url: "https://discords.com/bots/bot/756052319417925633" },
  { name: "discordforge.org", url: "https://discordforge.org/bot/756052319417925633" },
];

const FAQ = [
  {
    q: "Is Tether free?",
    a: "Yes, completely. Every command is free, with no premium tier or paywall.",
  },
  {
    q: "What permissions does it need?",
    a: "Only what each command requires. Every command's exact permission requirements are listed on the commands page.",
  },
  {
    q: "Can I disable features I don't use?",
    a: "Yes. Every module, and every individual command inside it, can be toggled off per server.",
  },
  {
    q: "Is my server's data safe?",
    a: "Tether only stores what its enabled features need, like reminders or a custom prefix. Nothing more.",
  },
];

const STEPS = [
  { step: "1", title: "Add to Discord", desc: "Click the button above and pick your server from the list." },
  { step: "2", title: "Authorize", desc: "Approve the permissions. Each command only requests what it needs." },
  { step: "3", title: "Type /help", desc: "See every command, organized by module, right inside Discord." },
];

const MODULES = [
  {
    eyebrow: "Admin",
    title: "Configure once, forget it.",
    desc: "Sticky messages, auto-nicknames, status roles, and per-command permissions let you set your server's rules and have Tether enforce them.",
    commands: [
      { name: "/sticky set", desc: "Pin a repeating message to a channel" },
      { name: "/autonick", desc: "Rename members on join via template" },
      { name: "/statusrole add", desc: "Auto-assign a role by status text" },
      { name: "/prefix", desc: "Change the bot's command prefix" },
    ],
  },
  {
    eyebrow: "Moderation",
    title: "Moderation that doesn't get in the way.",
    desc: "Ban, kick, purge, and lock channels in one command. Adaptive slowmode calms chat spam automatically, no babysitting required.",
    commands: [
      { name: "/ban", desc: "Ban a member, with an optional reason" },
      { name: "/purge", desc: "Bulk delete by count, bots, or images" },
      { name: "/lock", desc: "Lock a channel from further messages" },
      { name: "/slowmode auto", desc: "Adaptive slowmode based on activity" },
    ],
  },
  {
    eyebrow: "Utility",
    title: "The everyday stuff, done well.",
    desc: "Reminders, AFK status, server info, and AI-powered chat summaries mean nobody has to scroll up 200 messages to catch up.",
    commands: [
      { name: "/remind", desc: "Natural syntax reminders like 30m or 2h" },
      { name: "/afk", desc: "Set an away status members will see" },
      { name: "/summarize", desc: "AI summary of recent channel activity" },
      { name: "/userinfo", desc: "Full member info in one embed" },
    ],
  },
  {
    eyebrow: "Valorant",
    title: "Stats your server actually wants.",
    desc: "Real-time rank, match history, and store previews pulled straight from Riot's API. Link an account once, never re-enter it.",
    commands: [
      { name: "/val profile", desc: "Rank, tier, RR, and season history" },
      { name: "/val stats", desc: "K/D, ACS, ADR, headshot percentage" },
      { name: "/val store", desc: "Today's featured skins and bundles" },
      { name: "/val link", desc: "Connect a Riot account permanently" },
    ],
  },
  {
    eyebrow: "Information",
    title: "Answers, without leaving Discord.",
    desc: "Latency, uptime, member counts, and a searchable help menu. Everything you need to know about the bot or your server, on demand.",
    commands: [
      { name: "/help", desc: "Browse every command by category" },
      { name: "/stats", desc: "Uptime, latency, memory, and shard info" },
      { name: "/membercount", desc: "Total, human, and bot member counts" },
      { name: "/ping", desc: "API and WebSocket latency" },
    ],
  },
];

export default function Home() {
  const [stats, setStats] = useState(null);
  const [update, setUpdate] = useState(null);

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

  useEffect(() => {
    if (stats?.avatar_url) {
      const favicon = document.getElementById("dynamic-favicon");
      favicon?.setAttribute("type", "image/png");
      favicon?.setAttribute("href", stats.avatar_url);
    }
  }, [stats]);

  const memberDisplay =
    stats?.members == null
      ? "-"
      : stats.members >= 1000
        ? `${(stats.members / 1000).toFixed(1)}K`
        : stats.members.toLocaleString();

  return (
    <>
      <Navbar active="home" avatarUrl={stats?.avatar_url} />

      <main>
      {/* Hero */}
      <section className="relative w-full pt-36 pb-24 px-4 sm:px-6 lg:px-8">
        <div className="relative max-w-6xl mx-auto grid lg:grid-cols-[1.05fr_0.95fr] gap-16 items-center">
          <div className="text-center lg:text-left">
            <div className="inline-flex items-center gap-2 text-xs text-zinc-400 mb-6">
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-brand opacity-75" />
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-brand" />
              </span>
              Free · {stats?.guilds != null ? `${stats.guilds.toLocaleString()}+ servers` : "actively maintained"}
            </div>

            <h1 className="text-4xl md:text-6xl font-semibold mb-5 leading-[1.08] text-white">
              Server management,<br />
              without the <span className="text-brand">bloat</span>.
            </h1>

            <p className="text-lg text-zinc-400 mb-8 max-w-lg mx-auto lg:mx-0">
              Moderation, utility, and Valorant analytics in one bot. Clean commands, reliable uptime, nothing you don't need.
            </p>

            <div className="flex flex-col sm:flex-row items-center gap-4 justify-center lg:justify-start mb-8">
              <a href={INVITE_URL} className="btn-primary px-6 py-3 rounded-md font-medium inline-flex items-center justify-center gap-2 w-full sm:w-auto">
                <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M20.317 4.37a19.79 19.79 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057a.082.082 0 0 0 .031.057 19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028 14.09 14.09 0 0 0 1.226-1.994.076.076 0 0 0-.041-.106 13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128c.126-.094.252-.192.372-.291a.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.099.246.198.373.292a.077.077 0 0 1-.006.127 12.3 12.3 0 0 1-1.873.892.076.076 0 0 0-.04.106c.36.698.772 1.363 1.225 1.993a.076.076 0 0 0 .084.029 19.84 19.84 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.548-13.66a.061.061 0 0 0-.031-.03zM8.02 15.33c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.955 2.418-2.157 2.418zm7.975 0c-1.183 0-2.157-1.085-2.157-2.419 0-1.333.955-2.419 2.157-2.419 1.21 0 2.176 1.096 2.157 2.42 0 1.333-.946 2.418-2.157 2.418z" />
                </svg>
                Add to Discord
              </a>
              <a href="/commands" className="text-sm text-zinc-400 hover:text-white transition-colors inline-flex items-center gap-1.5">
                View all commands
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 8l4 4m0 0l-4 4m4-4H3" />
                </svg>
              </a>
            </div>

            <div className="flex items-center justify-center lg:justify-start gap-4 text-sm text-zinc-400">
              <span>No credit card</span>
              <span className="w-1 h-1 rounded-full bg-zinc-700" />
              <span>{stats ? `${stats.latency_ms}ms latency` : "Low latency"}</span>
              <span className="w-1 h-1 rounded-full bg-zinc-700" />
              <span>{stats ? stats.uptime : "-"} uptime</span>
            </div>
          </div>

          <Reveal className="hidden lg:block" delay={100}>
            <DiscordPreview stats={stats} />
          </Reveal>
        </div>
      </section>

      {/* Trust strip + Vote rewards, one cohesive "community" section */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <div className="max-w-6xl mx-auto">
          <Reveal className="text-center mb-14">
            <p className="eyebrow">Verified by</p>
            <div className="flex flex-wrap justify-center gap-x-8 gap-y-3 text-sm text-zinc-400">
              {VERIFIED_BY.map(({ name, url }) => (
                <a key={name} href={url} target="_blank" rel="noopener noreferrer" className="hover:text-white transition-colors">
                  {name}
                </a>
              ))}
            </div>
          </Reveal>

          <Reveal as="div" delay={80} className="surface rounded-xl max-w-3xl mx-auto p-8 flex flex-col sm:flex-row items-center gap-6 text-center sm:text-left">
            <div className="flex-1">
              <p className="eyebrow">Vote rewards</p>
              <h2 className="text-xl font-semibold text-white mb-2">Voting earns you perks.</h2>
              <p className="text-zinc-400 text-sm">
                Vote for Tether on any listed platform to earn credits, then redeem them in-server for perks like No Prefix mode.
              </p>
            </div>
            <a href="https://top.gg/bot/756052319417925633/vote" className="btn-secondary px-5 py-2.5 rounded-md font-medium text-sm shrink-0">
              Vote now
            </a>
          </Reveal>
        </div>
      </section>

      {/* Modules, alternating rows */}
      <section id="modules" className="py-24 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <div className="max-w-7xl mx-auto">
          <Reveal className="max-w-lg mb-20">
            <p className="eyebrow">Modules</p>
            <h2 className="text-3xl md:text-4xl font-semibold text-white mb-3">Five modules. Independently toggleable.</h2>
            <p className="text-zinc-400">Turn off what you don't need, per server.</p>
          </Reveal>

          <div className="space-y-24">
            {MODULES.map((mod, i) => (
              <Reveal
                key={mod.title}
                className={`grid md:grid-cols-2 gap-10 items-center ${i % 2 === 1 ? "md:[&>*:first-child]:order-2" : ""}`}
              >
                <div>
                  <p className="eyebrow">{mod.eyebrow}</p>
                  <h3 className="text-2xl md:text-3xl font-semibold text-white mb-4">{mod.title}</h3>
                  <p className="text-zinc-400 leading-relaxed">{mod.desc}</p>
                </div>
                <CommandPalette commands={mod.commands} />
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* Free tools teaser */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <Reveal as="div" className="max-w-6xl mx-auto text-center">
          <p className="eyebrow">Free tools</p>
          <h2 className="text-3xl md:text-4xl font-semibold text-white mb-3">Try it before you add it.</h2>
          <p className="text-zinc-400 mb-10 max-w-lg mx-auto">
            Four of Tether&apos;s commands run right here in your browser, no bot required.
          </p>
          <div className="flex flex-wrap justify-center gap-3">
            {TOOLS.map((tool) => (
              <a
                key={tool.href}
                href={tool.href}
                className="btn-secondary px-5 py-2.5 rounded-md text-sm font-medium inline-flex items-center gap-2"
              >
                <tool.icon className="w-4 h-4" strokeWidth={2} aria-hidden="true" />
                {tool.label}
              </a>
            ))}
          </div>
        </Reveal>
      </section>

      <LatestUpdate update={update} />

      {/* Stats, single hairline bar instead of cards */}
      <section id="stats" className="py-24 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <div className="max-w-6xl mx-auto">
          <Reveal className="surface rounded-xl grid grid-cols-2 md:grid-cols-4 divide-y sm:divide-y-0 divide-zinc-800">
            <div className="p-8 text-center md:border-r border-zinc-800">
              <div className="text-3xl font-semibold text-white mb-1">
                <StatCounter value={stats?.guilds ?? null} />
              </div>
              <p className="text-sm text-zinc-400">Servers</p>
            </div>
            <div className="p-8 text-center md:border-r border-zinc-800">
              <div className="text-3xl font-semibold text-white mb-1">{memberDisplay}</div>
              <p className="text-sm text-zinc-400">Members</p>
            </div>
            <div className="p-8 text-center md:border-r border-zinc-800">
              <div className="text-3xl font-semibold text-white mb-1">
                <StatCounter value={stats?.latency_ms ?? null} suffix="ms" />
              </div>
              <p className="text-sm text-zinc-400">Latency</p>
            </div>
            <div className="p-8 text-center">
              <div className="text-3xl font-semibold text-white mb-1">{stats ? stats.uptime : "-"}</div>
              <p className="text-sm text-zinc-400">Uptime</p>
            </div>
          </Reveal>
        </div>
      </section>

      {/* How it works */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <div className="max-w-4xl mx-auto">
          <Reveal className="text-center mb-14">
            <p className="eyebrow">How it works</p>
            <h2 className="text-3xl md:text-4xl font-semibold text-white">Three steps. That's it.</h2>
          </Reveal>
          <div className="grid sm:grid-cols-3 gap-10">
            {STEPS.map((s, i) => (
              <Reveal key={s.title} delay={i * 80} className="text-center sm:text-left">
                <div className="w-8 h-8 rounded-full border border-zinc-700 flex items-center justify-center text-sm font-semibold text-brand mb-4 mx-auto sm:mx-0">
                  {s.step}
                </div>
                <h3 className="text-lg font-semibold text-white mb-2">{s.title}</h3>
                <p className="text-zinc-400 text-sm">{s.desc}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="py-24 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <div className="max-w-2xl mx-auto">
          <Reveal className="mb-12">
            <p className="eyebrow">FAQ</p>
            <h2 className="text-3xl md:text-4xl font-semibold text-white">Before you add it</h2>
          </Reveal>
          <div className="divide-y divide-zinc-800/60">
            {FAQ.map((item, i) => (
              <Reveal as="details" key={item.q} className="group py-5" delay={i * 40}>
                <summary className="flex items-center justify-between gap-4 cursor-pointer text-white font-medium list-none">
                  {item.q}
                  <svg className="w-4 h-4 text-zinc-500 shrink-0 transition-transform duration-200 group-open:rotate-45" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 5v14M5 12h14" />
                  </svg>
                </summary>
                <p className="text-zinc-400 mt-3 leading-relaxed">{item.a}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-28 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
        <Reveal as="div" className="max-w-xl mx-auto text-center">
          <h2 className="text-3xl md:text-4xl font-semibold text-white mb-4">Ready to wire up your server?</h2>
          <p className="text-zinc-400 mb-8">Takes ten seconds. Use <code className="text-brand">/help</code> once it's in.</p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <a href={INVITE_URL} className="btn-primary px-6 py-3 rounded-md font-medium">Add to Discord</a>
            <a href="https://discord.gg/5UqVvZj" className="btn-secondary px-6 py-3 rounded-md font-medium">Support Server</a>
          </div>
          <div className="mt-10 flex justify-center">
            <SupportWidget />
          </div>
        </Reveal>
      </section>
      </main>

      <Footer avatarUrl={stats?.avatar_url} />
    </>
  );
}
