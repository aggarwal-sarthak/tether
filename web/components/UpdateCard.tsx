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
  );
}
