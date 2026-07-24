import { renderMarkdown } from "../lib/markdown";

export default function LatestUpdate({ update }) {
  if (!update || (!update.title && !update.description)) return null;

  const accent = update.color != null ? `#${update.color.toString(16).padStart(6, "0")}` : "#FB7C04";
  const date = update.timestamp
    ? new Date(update.timestamp).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
    : null;

  return (
    <section className="py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
      <div className="max-w-2xl mx-auto">
        <div className="flex items-center justify-between gap-4 mb-3">
          <p className="eyebrow mb-0">Latest update</p>
          <a href="/changelog" className="text-sm text-zinc-400 hover:text-white transition-colors">
            Full changelog
          </a>
        </div>
        <div className="surface rounded-xl overflow-hidden flex">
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
      </div>
    </section>
  );
}
