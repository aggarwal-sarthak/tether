"use client";

import { useMemo, useState } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { INVITE_URL } from "../lib/api";

function parseColor(input) {
  const s = input.trim();

  const hexMatch = s.match(/^#?([0-9a-f]{6}|[0-9a-f]{3})$/i);
  if (hexMatch) {
    let hex = hexMatch[1];
    if (hex.length === 3) {
      hex = hex.split("").map((c) => c + c).join("");
    }
    const r = parseInt(hex.slice(0, 2), 16);
    const g = parseInt(hex.slice(2, 4), 16);
    const b = parseInt(hex.slice(4, 6), 16);
    return { r, g, b };
  }

  const rgbMatch = s.match(/^rgb\(?\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)?$/i);
  if (rgbMatch) {
    const [r, g, b] = rgbMatch.slice(1, 4).map(Number);
    if ([r, g, b].every((v) => v >= 0 && v <= 255)) return { r, g, b };
  }

  return null;
}

function rgbToHex({ r, g, b }) {
  return "#" + [r, g, b].map((v) => v.toString(16).padStart(2, "0")).join("");
}

function rgbToHsl({ r, g, b }) {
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

export default function ColorTool() {
  const [input, setInput] = useState("#FB7C04");

  const color = useMemo(() => parseColor(input), [input]);
  const hex = color ? rgbToHex(color) : null;
  const hsl = color ? rgbToHsl(color) : null;

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-lg mx-auto">
            <p className="eyebrow">Free tool</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Color Preview</h1>
            <p className="text-zinc-400 mb-10">
              Paste a hex or rgb() value to preview it. The same tool runs as{" "}
              <code className="text-brand">/color</code> in Discord.
            </p>

            <label htmlFor="color-input" className="sr-only">Color value</label>
            <input
              id="color-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="#FB7C04 or rgb(251, 124, 4)"
              spellCheck={false}
              className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
            />

            {color ? (
              <div className="surface rounded-xl mt-6 overflow-hidden">
                <div className="h-32" style={{ backgroundColor: hex }} />
                <div className="grid grid-cols-3 divide-x divide-zinc-800 text-center">
                  <div className="p-4">
                    <p className="text-xs text-zinc-400 uppercase tracking-wide mb-1">Hex</p>
                    <p className="text-sm font-mono text-white">{hex}</p>
                  </div>
                  <div className="p-4">
                    <p className="text-xs text-zinc-400 uppercase tracking-wide mb-1">RGB</p>
                    <p className="text-sm font-mono text-white">{color.r}, {color.g}, {color.b}</p>
                  </div>
                  <div className="p-4">
                    <p className="text-xs text-zinc-400 uppercase tracking-wide mb-1">HSL</p>
                    <p className="text-sm font-mono text-white">{hsl.h}, {hsl.s}%, {hsl.l}%</p>
                  </div>
                </div>
              </div>
            ) : (
              <p className="mt-6 text-sm text-red-400">
                Couldn't read that as a color. Try a hex code like #FB7C04 or rgb(251, 124, 4).
              </p>
            )}

            <div className="mt-16 pt-8 border-t border-zinc-800/60 text-center">
              <p className="text-zinc-400 mb-5">Want this without leaving Discord?</p>
              <a href={INVITE_URL} className="btn-primary px-6 py-3 rounded-md font-medium inline-block">
                Add to Discord
              </a>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
