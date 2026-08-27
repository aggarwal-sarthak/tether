"use client";

import { useMemo, useState } from "react";
import { Check, Copy } from "lucide-react";
import ToolPage from "./ToolPage";

interface Rgb { r: number; g: number; b: number }
interface Hsl { h: number; s: number; l: number }

function parseColor(input: string): Rgb | null {
  const s = input.trim();

  const hexMatch = s.match(/^#?([0-9a-f]{6}|[0-9a-f]{3})$/i);
  if (hexMatch) {
    let hex = hexMatch[1];
    if (hex.length === 3) hex = hex.split("").map((c) => c + c).join("");
    return {
      r: parseInt(hex.slice(0, 2), 16),
      g: parseInt(hex.slice(2, 4), 16),
      b: parseInt(hex.slice(4, 6), 16),
    };
  }

  const rgbMatch = s.match(/^rgb\(?\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)?$/i);
  if (rgbMatch) {
    const [r, g, b] = rgbMatch.slice(1, 4).map(Number);
    if ([r, g, b].every((v) => v >= 0 && v <= 255)) return { r, g, b };
  }

  return null;
}

function rgbToHex({ r, g, b }: Rgb): string {
  return "#" + [r, g, b].map((v) => v.toString(16).padStart(2, "0")).join("");
}

function rgbToHsl({ r, g, b }: Rgb): Hsl {
  const rn = r / 255, gn = g / 255, bn = b / 255;
  const max = Math.max(rn, gn, bn), min = Math.min(rn, gn, bn);
  const l = (max + min) / 2;
  if (max === min) return { h: 0, s: 0, l: Math.round(l * 100) };

  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  let h;
  if (max === rn) h = ((gn - bn) / d) % 6;
  else if (max === gn) h = (bn - rn) / d + 2;
  else h = (rn - gn) / d + 4;
  h = Math.round(h * 60);
  if (h < 0) h += 360;

  return { h, s: Math.round(s * 100), l: Math.round(l * 100) };
}

/** Relative luminance, so the swatch label stays readable on any colour. */
function luminance({ r, g, b }: Rgb): number {
  const f = (v: number) => {
    const n = v / 255;
    return n <= 0.03928 ? n / 12.92 : Math.pow((n + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}

function CopyRow({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={() => {
        navigator.clipboard?.writeText(value).then(
          () => {
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          },
          () => {}
        );
      }}
      className="group flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors duration-fast ease-out hover:bg-surface-2"
      aria-label={`Copy ${label} value ${value}`}
    >
      <span className="text-xs font-medium uppercase tracking-wider text-ink-3">{label}</span>
      <span className="flex items-center gap-2">
        <span className="font-mono text-[13px] text-ink">{value}</span>
        {copied ? (
          <Check className="h-3.5 w-3.5 text-ok" aria-hidden="true" />
        ) : (
          <Copy className="h-3.5 w-3.5 text-ink-3 opacity-0 transition-opacity group-hover:opacity-100" aria-hidden="true" />
        )}
      </span>
    </button>
  );
}

export default function ColorTool() {
  const [input, setInput] = useState("#FB7C04");

  const color = useMemo(() => parseColor(input), [input]);
  const hex = color ? rgbToHex(color) : null;
  const hsl = color ? rgbToHsl(color) : null;
  // White and black text are equally legible at luminance 0.179; picking the
  // better side of that crossover guarantees at least 4.58:1 on any colour.
  // (A 0.4 threshold put white on mid-orange at 2.6:1 — a real AA failure.)
  const dark = color ? luminance(color) < 0.179 : false;
  const empty = input.trim() === "";

  return (
    <ToolPage
      cmd="color"
      title="Color Preview"
      description={<>Paste a hex or rgb() value to preview it and copy it in any format.</>}
    >
      <label htmlFor="color-input" className="label">Color value</label>
      <input
        id="color-input"
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="#FB7C04 or rgb(251, 124, 4)"
        spellCheck={false}
        autoComplete="off"
        aria-invalid={!empty && !color}
        className="field h-12 px-4 font-mono"
      />

      {color && hsl && hex ? (
        <div className="card mt-4 overflow-hidden">
          {/* The value sits on the swatch itself, flipping to dark text on
              light colours so it stays legible across the whole range. */}
          <div
            className="flex h-40 items-end p-4"
            style={{ backgroundColor: hex }}
          >
            <span className={`font-mono text-sm ${dark ? "text-white" : "text-black"}`}>{hex}</span>
          </div>
          <div className="divide-y divide-line-soft border-t border-line">
            <CopyRow label="Hex" value={hex} />
            <CopyRow label="RGB" value={`rgb(${color.r}, ${color.g}, ${color.b})`} />
            <CopyRow label="HSL" value={`hsl(${hsl.h}, ${hsl.s}%, ${hsl.l}%)`} />
          </div>
        </div>
      ) : empty ? (
        <p className="hint">Enter a color above to preview it.</p>
      ) : (
        <p className="hint text-danger" role="alert">
          That isn&apos;t a color we recognise. Try a hex code like #FB7C04 or rgb(251, 124, 4).
        </p>
      )}
    </ToolPage>
  );
}
