function renderInline(text, keyPrefix) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    const bold = part.match(/^\*\*([^*]+)\*\*$/);
    if (bold) {
      return (
        <strong key={`${keyPrefix}-${i}`} className="text-white font-semibold">
          {bold[1]}
        </strong>
      );
    }
    const code = part.match(/^`([^`]+)`$/);
    if (code) {
      return (
        <code key={`${keyPrefix}-${i}`} className="text-xs bg-zinc-800 text-zinc-300 px-1 py-0.5 rounded">
          {code[1]}
        </code>
      );
    }
    return <span key={`${keyPrefix}-${i}`}>{part}</span>;
  });
}

function renderMarkdown(text) {
  const blocks = [];
  let listBuffer = [];

  const flushList = () => {
    if (listBuffer.length) {
      blocks.push(
        <ul key={`list-${blocks.length}`} className="list-disc list-inside space-y-0.5">
          {listBuffer}
        </ul>
      );
      listBuffer = [];
    }
  };

  text.split("\n").forEach((line, i) => {
    const heading = line.match(/^#{1,3}\s+(.*)/);
    const bullet = line.match(/^[-*]\s+(.*)/);

    if (heading) {
      flushList();
      blocks.push(
        <p key={`h-${i}`} className="text-white font-semibold text-sm mt-3 first:mt-0 mb-1">
          {renderInline(heading[1], `h-${i}`)}
        </p>
      );
    } else if (bullet) {
      listBuffer.push(
        <li key={`li-${i}`} className="text-zinc-400">
          {renderInline(bullet[1], `li-${i}`)}
        </li>
      );
    } else if (line.trim()) {
      flushList();
      blocks.push(
        <p key={`p-${i}`} className="text-zinc-400">
          {renderInline(line, `p-${i}`)}
        </p>
      );
    }
  });
  flushList();
  return blocks;
}

export default function LatestUpdate({ update }) {
  if (!update || (!update.title && !update.description)) return null;

  const accent = update.color != null ? `#${update.color.toString(16).padStart(6, "0")}` : "#FB7C04";
  const date = update.timestamp
    ? new Date(update.timestamp).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })
    : null;

  return (
    <section className="py-20 px-4 sm:px-6 lg:px-8 border-t border-zinc-800/60">
      <div className="max-w-2xl mx-auto">
        <p className="eyebrow">Latest update</p>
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
