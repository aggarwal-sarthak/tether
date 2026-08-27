import { ArrowRight } from "lucide-react";
import UpdateCard from "./UpdateCard";
import type { UpdateEntry } from "../lib/types";

interface LatestUpdateProps {
  update: UpdateEntry | null;
}

export default function LatestUpdate({ update }: LatestUpdateProps) {
  if (!update || (!update.title && !update.description)) return null;

  return (
    <section className="rule">
      <div className="shell section-sm">
        <div className="mx-auto max-w-2xl">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <p className="eyebrow">Latest update</p>
            <a
              href="/changelog"
              className="group inline-flex items-center gap-1.5 text-[13px] font-medium text-ink-2 transition-colors hover:text-ink"
            >
              Full changelog
              <ArrowRight
                className="h-3.5 w-3.5 transition-transform duration-fast ease-out group-hover:translate-x-0.5"
                aria-hidden="true"
              />
            </a>
          </div>
          <UpdateCard update={update} />
        </div>
      </div>
    </section>
  );
}
