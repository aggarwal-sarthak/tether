import UpdateCard from "./UpdateCard";
import type { UpdateEntry } from "../lib/types";

interface LatestUpdateProps {
  update: UpdateEntry | null;
}

export default function LatestUpdate({ update }: LatestUpdateProps) {
  if (!update || (!update.title && !update.description)) return null;

  return (
    <section className="relative py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center justify-between gap-4 mb-3">
          <p className="eyebrow mb-0">Latest update</p>
          <a href="/changelog" className="text-sm text-zinc-400 hover:text-white transition-colors">
            Full changelog
          </a>
        </div>
        <UpdateCard update={update} />
      </div>
    </section>
  );
}
