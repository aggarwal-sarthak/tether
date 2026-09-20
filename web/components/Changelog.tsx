import { Rss } from "lucide-react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import UpdateCard from "./UpdateCard";
import EmptyState from "./EmptyState";
import { API_BASE } from "../lib/api";
import type { UpdateEntry } from "../lib/types";

/** Entries come from the build-time fetch, so the timeline is in the static HTML. */
export default function Changelog({ initial }: { initial: UpdateEntry[] }) {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar active="changelog" />
      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="mx-auto max-w-2xl">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="eyebrow mb-3">Changelog</p>
                <h1 className="h-page">Every update, in order.</h1>
              </div>
              <a href={`${API_BASE}/updatelog/rss.xml`} className="btn-secondary btn-sm">
                <Rss className="h-3.5 w-3.5" strokeWidth={2} aria-hidden="true" />
                RSS
              </a>
            </div>
            <p className="lede mt-3 mb-10">
              Posted straight from Discord whenever Tether ships something new.
            </p>

            {initial.length === 0 ? (
              <EmptyState icon={Rss} title="Nothing yet" message="No updates have been posted. Check back soon." />
            ) : (
              /* Timeline rail: the left border ties entries into one sequence
                 rather than a pile of unrelated cards. */
              <ol className="relative space-y-4 border-l border-line pl-6">
                {initial.map((update, i) => (
                  <li key={i} className="relative">
                    <span
                      className="absolute -left-[1.8125rem] top-5 h-2 w-2 rounded-full border-2 border-surface bg-line-strong"
                      aria-hidden="true"
                    />
                    <UpdateCard update={update} />
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
