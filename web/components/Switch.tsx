interface SwitchProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
  busy?: boolean;
  label?: string;
}

export default function Switch({ checked, onChange, disabled, busy, label }: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      aria-busy={busy}
      disabled={disabled || busy}
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-6 w-10 shrink-0 items-center rounded-full border transition-colors duration-fast ease-out ${
        checked ? "bg-brand border-brand-dark" : "bg-surface-3 border-line-strong"
      } ${disabled || busy ? "opacity-45 cursor-not-allowed" : "cursor-pointer"}`}
    >
      {/* The knob carries the motion; the track only changes colour, so the
          state change reads as a physical throw rather than a repaint. */}
      <span
        className={`pointer-events-none ml-0.5 block h-[18px] w-[18px] rounded-full bg-white shadow-sm transition-transform duration-fast ease-out ${
          checked ? "translate-x-4" : "translate-x-0"
        } ${busy ? "animate-pulse" : ""}`}
      />
    </button>
  );
}
