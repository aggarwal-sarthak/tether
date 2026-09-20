import type { Metadata } from "next";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ShieldAlert } from "lucide-react";
import Navbar from "../../../components/Navbar";
import Footer from "../../../components/Footer";
import Cmd from "../../../components/Cmd";
import { pageMetadata } from "../../../lib/metadata";
import { getCatalog } from "../../../lib/catalog";
import { categoryMeta } from "../../../lib/categories";
import { INVITE_URL, SITE_URL } from "../../../lib/api";
import { TOOLS } from "../../../lib/tools";
import type { CatalogCommand } from "../../../lib/types";

export const dynamic = "force-static";
export const dynamicParams = false;

export async function generateStaticParams() {
  const commands = await getCatalog();
  return commands.map((c) => ({ name: c.name }));
}

async function find(name: string): Promise<{ cmd: CatalogCommand; all: CatalogCommand[] }> {
  const all = await getCatalog();
  const cmd = all.find((c) => c.name === name);
  if (!cmd) throw new Error(`No command named "${name}" in the catalogue.`);
  return { cmd, all };
}

/** The two commands whose API description is blank still need a real sentence. */
function summarise(cmd: CatalogCommand): string {
  if (cmd.description) return cmd.description;
  const label = categoryMeta(cmd.category).label.toLowerCase();
  return cmd.subcommands.length
    ? `Tether's ${label} command for ${cmd.name}, with ${cmd.subcommands.join(", ")}.`
    : `Tether's ${label} command for ${cmd.name}.`;
}

export async function generateMetadata({ params }: { params: Promise<{ name: string }> }): Promise<Metadata> {
  const { name } = await params;
  const { cmd } = await find(name);
  const label = categoryMeta(cmd.category).label;
  const summary = summarise(cmd).trim();
  const sentence = /[.!?]$/.test(summary) ? summary : `${summary}.`;
  return pageMetadata(
    `/${cmd.name} command`,
    `${sentence} A free ${label.toLowerCase()} command for Discord, no premium tier.`,
    `/commands/${cmd.name}`
  );
}

export default async function CommandPage({ params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  const { cmd, all } = await find(name);
  const meta = categoryMeta(cmd.category);
  const tool = TOOLS.find((t) => t.cmd === cmd.name);
  const related = all.filter((c) => c.category === cmd.category && c.name !== cmd.name).slice(0, 8);

  const breadcrumb = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Commands", item: `${SITE_URL}/commands` },
      { "@type": "ListItem", position: 2, name: `/${cmd.name}`, item: `${SITE_URL}/commands/${cmd.name}` },
    ],
  };

  return (
    <div className="flex min-h-screen flex-col">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumb) }} />
      <Navbar active="commands" />

      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="mx-auto max-w-2xl">
            <Link
              prefetch={false}
              href="/commands"
              className="group inline-flex items-center gap-1.5 text-[13px] font-medium text-ink-2 transition-colors hover:text-ink"
            >
              <ArrowLeft
                className="h-3.5 w-3.5 transition-transform duration-fast ease-out group-hover:-translate-x-0.5"
                aria-hidden="true"
              />
              All commands
            </Link>

            <div className="mt-5 flex flex-wrap items-center gap-3">
              <h1 className="h-page">
                <span className="text-brand" aria-hidden="true">/</span>
                <span className="font-mono">{cmd.name}</span>
              </h1>
              <span className="badge-brand">
                <meta.icon className="h-3 w-3" strokeWidth={2} aria-hidden="true" />
                {meta.label}
              </span>
            </div>

            <p className="lede mt-3">{summarise(cmd)}</p>

            <dl className="mt-8 grid gap-3 sm:grid-cols-2">
              <div className="card p-4">
                <dt className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">Usage</dt>
                <dd className="mt-2">
                  <Cmd name={cmd.name} />
                </dd>
              </div>
              <div className="card p-4">
                <dt className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">
                  Required permission
                </dt>
                <dd className="mt-2">
                  {cmd.permissions?.length > 0 ? (
                    <span className="badge-warn">
                      <ShieldAlert className="h-3 w-3" aria-hidden="true" />
                      {cmd.permissions.join(", ")}
                    </span>
                  ) : (
                    <span className="badge-neutral">Anyone can run it</span>
                  )}
                </dd>
              </div>
            </dl>

            {cmd.subcommands?.length > 0 && (
              <section className="mt-10">
                <h2 className="rule-heading mb-3">
                  Subcommands
                  <span className="tabular-nums font-normal">{cmd.subcommands.length}</span>
                </h2>
                <ul className="stack">
                  {cmd.subcommands.map((sub) => (
                    <li key={sub} className="stack-row">
                      <Cmd name={`${cmd.name} ${sub}`} />
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {tool && (
              <section className="mt-10">
                <Link
                  prefetch={false}
                  href={tool.href}
                  className="card-link group flex items-center gap-4 p-5"
                >
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-line bg-surface-2">
                    <tool.icon className="h-5 w-5 text-brand" strokeWidth={2} aria-hidden="true" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium text-ink">Try {tool.name} in your browser</span>
                    <span className="block text-[13px] text-ink-2">
                      Runs locally, no bot required - same behaviour as in Discord.
                    </span>
                  </span>
                  <ArrowRight
                    className="h-4 w-4 shrink-0 text-ink-3 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                    aria-hidden="true"
                  />
                </Link>
              </section>
            )}

            {related.length > 0 && (
              <section className="mt-10">
                <h2 className="rule-heading mb-3">More {meta.label.toLowerCase()} commands</h2>
                <ul className="flex flex-wrap gap-1.5">
                  {related.map((r) => (
                    <li key={r.name}>
                      <Link
                        prefetch={false}
                        href={`/commands/${r.name}`}
                        className="inline-flex h-8 items-center rounded-lg border border-line px-3 font-mono text-[13px] text-ink-2 transition-colors duration-fast ease-out hover:bg-surface-1 hover:text-ink"
                      >
                        /{r.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            <div className="mt-12 flex flex-col items-start gap-4 border-t border-line-soft pt-8 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-sm text-ink-2">
                Run <Cmd name={cmd.name} /> in your own server.
              </p>
              <a href={INVITE_URL} className="btn-primary btn-md shrink-0">
                Add to Discord
              </a>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
