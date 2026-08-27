import type { ReactNode } from "react";

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    const bold = part.match(/^\*\*([^*]+)\*\*$/);
    if (bold) {
      return (
        <strong key={`${keyPrefix}-${i}`} className="font-semibold text-ink">
          {bold[1]}
        </strong>
      );
    }
    const code = part.match(/^`([^`]+)`$/);
    if (code) {
      return (
        <code key={`${keyPrefix}-${i}`} className="cmd">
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
        <ul key={`list-${blocks.length}`} className="space-y-1">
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
        <p key={`h-${i}`} className="mb-1 mt-3 text-sm font-semibold text-ink first:mt-0">
          {renderInline(heading[1], `h-${i}`)}
        </p>
      );
    } else if (bullet) {
      listBuffer.push(
        // Custom marker: list-disc sits too far from the text once the list is
        // indented inside a card.
        <li key={`li-${i}`} className="relative pl-4 text-ink-2 before:absolute before:left-1 before:top-[0.55em] before:h-1 before:w-1 before:rounded-full before:bg-ink-3">
          {renderInline(bullet[1], `li-${i}`)}
        </li>
      );
    } else if (line.trim()) {
      flushList();
      blocks.push(
        <p key={`p-${i}`} className="text-ink-2">
          {renderInline(line, `p-${i}`)}
        </p>
      );
    }
  });
  flushList();
  return blocks;
}
