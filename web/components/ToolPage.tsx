import Link from "next/link";
import type { ReactNode } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import Cmd from "./Cmd";
import { INVITE_URL } from "../lib/api";
import { TOOLS } from "../lib/tools";

interface ToolPageProps {
  title: string;
  description: ReactNode;
  /** Matches TOOLS[].cmd so the switcher can mark the current tool. */
  cmd: string;
  children: ReactNode;
}

export default function ToolPage({ title, description, cmd, children }: ToolPageProps) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar active="tools" />
      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="mx-auto max-w-xl">
            <div className="mb-6 flex flex-wrap items-center gap-3">
              <h1 className="h-page">{title}</h1>
              <Cmd name={cmd} />
            </div>
            <p className="lede mb-8">{description}</p>

            {/* Without this, every tool was a dead end: switching meant going
                back to /tools first. */}
            <nav aria-label="Tools" className="scroll-strip -mx-5 mb-8 gap-1.5 px-5 max-sm:mask-fade-x sm:mx-0 sm:flex-wrap sm:px-0 sm:[contain:none]">
              {TOOLS.map((tool) => {
                const on = tool.cmd === cmd;
                return (
                  <Link prefetch={false}
                    key={tool.href}
                    href={tool.href}
                    aria-current={on ? "page" : undefined}
                    className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg border px-3 text-[13px] font-medium transition-colors duration-fast ease-out ${
                      on
                        ? "border-brand/50 bg-brand-dim text-ink"
                        : "border-line text-ink-2 hover:bg-surface-1 hover:text-ink"
                    }`}
                  >
                    <tool.icon className={`h-3.5 w-3.5 ${on ? "text-brand" : ""}`} strokeWidth={2} aria-hidden="true" />
                    {tool.name}
                  </Link>
                );
              })}
            </nav>

            {children}

            <div className="mt-12 flex flex-col items-start gap-4 border-t border-line-soft pt-8 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-sm text-ink-2">
                Run <Cmd name={cmd} /> without leaving Discord.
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
