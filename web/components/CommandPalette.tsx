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
      <div className="flex items-center gap-2 px-4 py-2.5 border-b border-zinc-800">
        <svg className="w-3.5 h-3.5 text-zinc-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M21 21l-4.35-4.35M11 19a8 8 0 100-16 8 8 0 000 16z" />
        </svg>
        <span className="text-xs text-zinc-600 font-mono">Type a command...</span>
      </div>
      <div>
        {commands.map((cmd, i) => (
          <div
            key={cmd.name}
            className={`flex items-center justify-between px-4 py-3 ${i !== commands.length - 1 ? "border-b border-zinc-900" : ""} ${i === 0 ? "bg-zinc-900/60" : ""}`}
          >
            <div className="min-w-0">
              <code className="text-sm text-brand font-mono">{cmd.name}</code>
              <p className="text-xs text-zinc-400 mt-0.5 truncate">{cmd.desc}</p>
            </div>
            {i === 0 && <span className="text-[10px] text-zinc-600 border border-zinc-800 rounded px-1.5 py-0.5 shrink-0">↵</span>}
          </div>
        ))}
      </div>
    </div>
  );
}
