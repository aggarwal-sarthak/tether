"use client";

import { useEffect, useState } from "react";
import { Rss } from "lucide-react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import UpdateCard from "./UpdateCard";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import type { UpdateEntry } from "../lib/types";

export default function ChangelogClient() {
  const [entries, setEntries] = useState<UpdateEntry[] | null>(null);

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
              {entries?.map((update, i) => (
                <UpdateCard key={i} update={update} />
              ))}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
