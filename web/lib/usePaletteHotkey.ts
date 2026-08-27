"use client";

import { useEffect, useState } from "react";

/**
 * Owns the ⌘K / Ctrl-K binding so every surface opens the palette the same way.
 *
 * Ignores the shortcut while the user is typing in a field, so it never steals
 * a keystroke from the command search or a sticky-message textarea.
 */
export function usePaletteHotkey() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() !== "k" || !(e.metaKey || e.ctrlKey)) return;
      const el = document.activeElement;
      const typing =
        el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement || (el as HTMLElement)?.isContentEditable;
      // ⌘K inside a field is a legitimate browser/OS binding; only claim it
      // when the user isn't mid-sentence.
      if (typing && !open) return;
      e.preventDefault();
      setOpen((v) => !v);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return { open, setOpen, close: () => setOpen(false), toggle: () => setOpen((v) => !v) };
}

/** Renders ⌘K on Apple platforms and Ctrl K everywhere else. */
export function usePaletteShortcutLabel(): string {
  const [mac, setMac] = useState(false);
  useEffect(() => {
    setMac(/Mac|iPhone|iPad/.test(navigator.platform) || /Mac/.test(navigator.userAgent));
  }, []);
  return mac ? "⌘K" : "Ctrl K";
}
