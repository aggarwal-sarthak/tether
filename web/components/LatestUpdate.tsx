"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import UpdateCard from "./UpdateCard";
import { API_BASE, API_FETCH_OPTIONS } from "../lib/api";
import type { UpdateEntry } from "../lib/types";

/**
 * Self-fetching so the rest of the home page can stay server-rendered: this is
 * the only section on it whose content changes between deploys.
 */
export default function LatestUpdate() {
  const [update, setUpdate] = useState<UpdateEntry | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/updatelog`, API_FETCH_OPTIONS)
      .then((r) => (r.ok ? r.json() : null))
      .then(setUpdate)
      .catch(() => {});
  }, []);

  if (!update || (!update.title && !update.description)) return null;

  return (
    <section className="rule">
      <div className="shell section-sm">
        <div className="mx-auto max-w-2xl">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <p className="eyebrow">Latest update</p>
            <Link prefetch={false}
              href="/changelog"
              className="group inline-flex items-center gap-1.5 text-[13px] font-medium text-ink-2 transition-colors hover:text-ink"
            >
              Full changelog
              <ArrowRight
                className="h-3.5 w-3.5 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                aria-hidden="true"
              />
            </Link>
          </div>
          <UpdateCard update={update} />
        </div>
      </div>
    </section>
  );
}
