import type { ReactNode } from "react";

function renderInline(text: string, keyPrefix: string): ReactNode[] {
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
        <code key={`${keyPrefix}-${i}`} className="text-xs bg-white/[0.06] text-zinc-300 px-1 py-0.5 rounded">
          {code[1]}
        </code>
      );
    }
    return <span key={`${keyPrefix}-${i}`}>{part}</span>;
  });
}

export function renderMarkdown(text: string): ReactNode[] {
  const blocks: ReactNode[] = [];
  let listBuffer: ReactNode[] = [];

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
