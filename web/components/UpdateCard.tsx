import { renderMarkdown } from "../lib/markdown";
import { BRAND_COLOR } from "../lib/theme";
import type { UpdateEntry } from "../lib/types";

interface UpdateCardProps {
  update: UpdateEntry;
}

export default function UpdateCard({ update }: UpdateCardProps) {
  const accent = update.color != null ? `#${update.color.toString(16).padStart(6, "0")}` : BRAND_COLOR;
  const date = update.timestamp
    ? new Date(update.timestamp).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
    : null;

  return (
    <article className="card overflow-hidden">
      {/* Discord embeds carry their colour on a left bar; keeping that makes
          posts recognisable as the same message members saw in-server. */}
      <div className="flex">
        <div className="w-1 shrink-0" style={{ background: accent }} aria-hidden="true" />
        <div className="min-w-0 flex-1 p-5">
          <div className="mb-2 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
            {update.title && <h2 className="font-display text-lg font-bold text-ink">{update.title}</h2>}
            {date && (
              <time className="shrink-0 font-mono text-xs text-ink-3" dateTime={update.timestamp ?? undefined}>
                {date}
              </time>
            )}
          </div>

          {update.description && (
            <div className="space-y-1.5 text-sm leading-relaxed">{renderMarkdown(update.description)}</div>
          )}

          {update.fields?.length > 0 && (
            <div className="mt-4 grid gap-4 border-t border-line-soft pt-4 sm:grid-cols-2">
              {update.fields.map((field) => (
                <div key={field.name}>
                  <p className="mb-1 text-xs font-semibold text-ink">{field.name}</p>
                  <div className="space-y-1 text-sm">{renderMarkdown(field.value)}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
