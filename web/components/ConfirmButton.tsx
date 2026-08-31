"use client";

import { useEffect, useRef, useState } from "react";
import { Trash2 } from "lucide-react";

interface ConfirmButtonProps {
  onConfirm: () => void;
  disabled?: boolean;
  /** Accessible name, e.g. "Remove alias bl". */
  label: string;
  idleText?: string;
  confirmText?: string;
  className?: string;
}

/**
 * Two-step destructive action. Every Remove/Delete in the dashboard used to
 * fire on a single click with no way back - one mis-tap dropped a sticky
 * message or an alias permanently.
 *
 * Inline rather than a modal: the choice stays where the item is, so you never
 * lose sight of which row you're about to destroy.
 */
export default function ConfirmButton({
  onConfirm,
  disabled,
  label,
  idleText = "Remove",
  confirmText = "Confirm",
  className = "",
}: ConfirmButtonProps) {
  const [armed, setArmed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  // Disarm on its own so a forgotten click isn't left primed on the page.
  useEffect(() => {
    if (!armed) return;
    timer.current = setTimeout(() => setArmed(false), 4000);
    return () => clearTimeout(timer.current);
  }, [armed]);

  return (
    <button
      type="button"
      disabled={disabled}
      aria-label={armed ? `${label} - confirm` : label}
      onClick={() => (armed ? (setArmed(false), onConfirm()) : setArmed(true))}
      onBlur={() => setArmed(false)}
      className={`${armed ? "btn-danger" : "btn-ghost text-ink-3 hover:text-danger"} btn-xs ${className}`}
    >
      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
      {armed ? confirmText : idleText}
    </button>
  );
}
