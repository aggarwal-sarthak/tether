import type { SelectHTMLAttributes } from "react";
import { ChevronDown } from "lucide-react";

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  /** Sizing/layout classes (e.g. "sm:w-48 shrink-0") applied to the wrapper, not the <select>. */
  className?: string;
}

export default function Select({ className = "", ...props }: SelectProps) {
  return (
    <div className={`relative ${className}`}>
      {/* Shares .field so selects and text inputs are one control, not lookalikes. */}
      <select {...props} className="field appearance-none pr-9 [color-scheme:dark]">
        {props.children}
      </select>
      <ChevronDown
        className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-3"
        aria-hidden="true"
      />
    </div>
  );
}
