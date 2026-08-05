import { Search } from "lucide-react";

interface Command {
  name: string;
  desc: string;
}

interface CommandPaletteProps {
  commands: Command[];
}

export default function CommandPalette({ commands }: CommandPaletteProps) {
  return (
    <div className="surface rounded-xl overflow-hidden" aria-hidden="true">
      <div className="flex items-center gap-2 px-4 py-2.5 border-b border-white/10">
        <Search className="w-3.5 h-3.5 text-zinc-600" aria-hidden="true" />
        <span className="text-xs text-zinc-600 font-mono">Type a command...</span>
      </div>
      <div>
        {commands.map((cmd, i) => (
          <div
            key={cmd.name}
            className={`flex items-center justify-between px-4 py-3 ${i !== commands.length - 1 ? "border-b border-white/5" : ""} ${i === 0 ? "bg-white/[0.04]" : ""}`}
          >
            <div className="min-w-0">
              <code className="text-sm text-brand font-mono">{cmd.name}</code>
              <p className="text-xs text-zinc-400 mt-0.5 truncate">{cmd.desc}</p>
            </div>
            {i === 0 && <span className="text-[10px] text-zinc-600 border border-white/10 rounded px-1.5 py-0.5 shrink-0">↵</span>}
          </div>
        ))}
      </div>
    </div>
  );
}
