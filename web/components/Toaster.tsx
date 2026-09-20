"use client";

import { Check, AlertCircle, X } from "lucide-react";
import { useToasts, dismissToast } from "../lib/toast";

export default function Toaster() {
  const toasts = useToasts();
  if (!toasts.length) return null;

  return (
    <div className="fixed inset-x-0 bottom-0 z-[80] flex flex-col items-center gap-2 p-4 pointer-events-none sm:items-end sm:p-6">
      {toasts.map((t) => {
        const Icon = t.kind === "ok" ? Check : AlertCircle;
        return (
          <div
            key={t.id}
            // A failed save has to interrupt; a confirmation should wait its turn.
            role={t.kind === "ok" ? "status" : "alert"}
            aria-live={t.kind === "ok" ? "polite" : "assertive"}
            className={`pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl border px-3.5 py-3 text-sm shadow-pop animate-toast-in ${
              t.kind === "ok" ? "border-ok/25 bg-[#0d1c17] text-ok" : "border-danger/30 bg-[#1d1114] text-danger"
            }`}
          >
            <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <p className="flex-1 text-ink">{t.text}</p>
            <button
              onClick={() => dismissToast(t.id)}
              className="-m-1 shrink-0 rounded p-1 text-ink-3 transition-colors hover:text-ink"
              aria-label="Dismiss"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
