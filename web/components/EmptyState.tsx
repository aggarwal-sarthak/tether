import type { ReactNode } from "react";
import type { LucideIcon } from "lucide-react";
import { Inbox } from "lucide-react";

interface EmptyStateProps {
  icon?: LucideIcon;
  message: string;
  action?: ReactNode;
}

export default function EmptyState({ icon: Icon = Inbox, message, action }: EmptyStateProps) {
  return (
    <div className="surface rounded-xl flex flex-col items-center gap-3 px-6 py-10 text-center">
      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-white/[0.04] border border-white/10">
        <Icon className="h-5 w-5 text-zinc-500" aria-hidden="true" />
      </div>
      <p className="text-sm text-zinc-400">{message}</p>
      {action}
    </div>
  );
}
