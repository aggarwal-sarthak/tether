"use client";

import { useEffect, useRef, useState } from "react";
import qrcode from "qrcode-generator";
import ToolPage from "./ToolPage";

const MAX_LEN = 900;

export default function QrTool() {
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const text = input.trim();
  const isEmpty = text.length === 0;

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;

    if (!text) {
      node.innerHTML = "";
      setError(null);
      return;
    }
    if (text.length > MAX_LEN) {
      node.innerHTML = "";
      setError(`Text must be under ${MAX_LEN} characters.`);
      return;
    }

    try {
      const qr = qrcode(0, "M");
      qr.addData(text);
      qr.make();
      node.innerHTML = qr.createSvgTag({ scalable: true });
      const svg = node.querySelector("svg");
      if (svg) {
        svg.setAttribute("width", "100%");
        svg.setAttribute("height", "100%");
      }
      setError(null);
    } catch {
      node.innerHTML = "";
      setError("Couldn't generate a QR code from that text.");
    }
  }, [text]);

  return (
    <ToolPage
      cmd="qr"
      title="QR Code Generator"
      description={<>Turn any text or URL into a scannable QR code, generated in your browser.</>}
    >
      <label htmlFor="qr-input" className="label">Text or URL</label>
      <input
        id="qr-input"
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="https://example.com"
        spellCheck={false}
        autoComplete="off"
        maxLength={MAX_LEN + 100}
        aria-invalid={!!error}
        className="field h-12 px-4 font-mono"
      />
      <div className="mt-1.5 flex items-center justify-between gap-3">
        <span className="hint mt-0">Nothing is uploaded - the code is drawn locally.</span>
        {!isEmpty && (
          <span className={`text-xs tabular-nums ${text.length > MAX_LEN ? "text-danger" : "text-ink-3"}`}>
            {text.length}/{MAX_LEN}
          </span>
        )}
      </div>

      {/* Fixed-height slot so the layout never jumps between states. */}
      <div className="card mt-4 flex min-h-[20rem] items-center justify-center p-6">
        {error ? (
          <p className="max-w-xs text-center text-sm text-danger" role="alert">{error}</p>
        ) : isEmpty ? (
          <p className="text-sm text-ink-3">Your QR code will appear here.</p>
        ) : (
          <div ref={containerRef} className="aspect-square w-full max-w-[16rem] rounded-lg bg-white p-3" />
        )}
      </div>
    </ToolPage>
  );
}
