import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { Inbox } from "lucide-react";

interface EmptyStateProps {
  icon?: LucideIcon;
  /** Short statement of what's absent. Optional - omit for incidental empties. */
  title?: string;
  message: string;
  action?: ReactNode;
}

export default function EmptyState({ icon: Icon = Inbox, title, message, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center rounded-xl border border-dashed border-line-strong px-6 py-12 text-center">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-surface-2 border border-line">
        <Icon className="h-5 w-5 text-ink-3" aria-hidden="true" />
      </div>
      {title && <p className="font-display text-[15px] font-bold text-ink">{title}</p>}
      <p className="mt-1 max-w-sm text-sm text-ink-2">{message}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
