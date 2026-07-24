"use client";

import { useEffect, useState } from "react";
import { Rss } from "lucide-react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import { renderMarkdown } from "../lib/markdown";

export default function ChangelogClient() {
  const [entries, setEntries] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/updatelog/history`, API_FETCH_OPTIONS)
      .then((r) => (r.ok ? r.json() : []))
      .then(setEntries)
      .catch(() => setEntries([]));
  }, []);

  return (
    <>
      <Navbar active="changelog" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mx-auto">
            <div className="flex items-center justify-between gap-4 mb-4">
              <p className="eyebrow mb-0">Changelog</p>
              <a
                href={`${API_BASE}/updatelog/rss.xml`}
                className="inline-flex items-center gap-1.5 text-sm text-zinc-400 hover:text-white transition-colors"
              >
                <Rss className="w-3.5 h-3.5" strokeWidth={2} aria-hidden="true" />
                RSS
              </a>
            </div>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Every update, in order.</h1>
            <p className="text-zinc-400 mb-14">Posted straight from Discord whenever Tether ships something new.</p>

            {entries === null && <p className="text-sm text-zinc-400">Loading...</p>}
            {entries?.length === 0 && <p className="text-sm text-zinc-400">No updates posted yet.</p>}

            <div className="space-y-6">
              {entries?.map((update, i) => {
                const accent = update.color != null ? `#${update.color.toString(16).padStart(6, "0")}` : "#FB7C04";
                const date = update.timestamp
                  ? new Date(update.timestamp).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
                  : null;

                return (
                  <div key={i} className="surface rounded-xl overflow-hidden flex">
                    <div className="w-1 shrink-0" style={{ background: accent }} />
                    <div className="flex-1 p-6">
                      <div className="flex items-center justify-between gap-4 mb-2">
                        {update.title && <h2 className="text-lg font-semibold text-white">{update.title}</h2>}
                        {date && <span className="text-xs text-zinc-500 shrink-0">{date}</span>}
                      </div>
                      {update.description && (
                        <div className="text-sm leading-relaxed space-y-1">{renderMarkdown(update.description)}</div>
                      )}
                      {update.fields?.length > 0 && (
                        <div className="mt-4 grid sm:grid-cols-2 gap-4">
                          {update.fields.map((field) => (
                            <div key={field.name}>
                              <p className="text-xs font-semibold text-white mb-0.5">{field.name}</p>
                              <div className="text-sm space-y-1">{renderMarkdown(field.value)}</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
