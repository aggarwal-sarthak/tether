import type { SelectHTMLAttributes } from "react";
import { ChevronDown } from "lucide-react";

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  /** Sizing/layout classes (e.g. "sm:w-48 shrink-0"), applied to the wrapper rather than the <select>. */
  className?: string;
}

export default function Select({ className = "", ...props }: SelectProps) {
  return (
    <div className={`relative ${className}`}>
      <select
        {...props}
        className="w-full appearance-none glass rounded-lg pl-3 pr-9 py-2 text-sm text-zinc-100 transition-colors duration-200 hover:border-white/20 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:border-brand/40 disabled:opacity-40 disabled:cursor-not-allowed [color-scheme:dark]"
      >
        {props.children}
      </select>
      <ChevronDown className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 text-zinc-500" aria-hidden="true" />
    </div>
  );
}
