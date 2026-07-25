"use client";

import { useEffect, useRef, useState } from "react";
import qrcode from "qrcode-generator";
import ToolPage from "./ToolPage";

const MAX_LEN = 900;

export default function QrTool() {
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const isEmpty = input.trim().length === 0;

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;

    const text = input.trim();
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
  }, [input]);

  return (
    <ToolPage
      title="QR Code Generator"
      description={
        <>Turn any text or URL into a QR code. The same generator runs as{" "}
          <code className="text-brand">/qr</code> in Discord.</>
      }
    >
      <label htmlFor="qr-input" className="sr-only">Text or URL</label>
      <input
        id="qr-input"
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="https://example.com"
        spellCheck={false}
        className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
      />

      {error ? (
        <p className="mt-6 text-sm text-red-400">{error}</p>
      ) : isEmpty ? (
        <div className="surface rounded-xl mt-6 p-12 flex items-center justify-center">
          <p className="text-sm text-zinc-500">Your QR code will appear here.</p>
        </div>
      ) : (
        <div className="surface rounded-xl mt-6 p-6 flex items-center justify-center">
          <div ref={containerRef} className="w-full max-w-[280px] aspect-square bg-white rounded-md p-3" />
        </div>
      )}
    </ToolPage>
  );
}
