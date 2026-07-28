"use client";

import { useMemo, useState } from "react";
import ToolPage from "./ToolPage";
import { safeEval, formatResult } from "../lib/calc";

export default function CalcTool() {
  const [input, setInput] = useState("sqrt(144) + 2 ** 5");

  const { result, error } = useMemo(() => {
    if (!input.trim()) return { result: null as string | null, error: null as string | null };
    try {
      return { result: formatResult(safeEval(input)), error: null };
    } catch (e) {
      return { result: null, error: (e as Error).message };
    }
  }, [input]);

  return (
    <ToolPage
      title="Calculator"
      description={
        <>Evaluate a math expression. The same evaluator runs as{" "}
          <code className="text-brand">/calc</code> in Discord.</>
      }
    >
      <label htmlFor="calc-input" className="sr-only">Math expression</label>
      <input
        id="calc-input"
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="sin(pi / 2) * 10"
        spellCheck={false}
        className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm font-mono focus:outline-none focus:border-zinc-700 transition-colors"
      />

      {error ? (
        <p className="mt-6 text-sm text-red-400">{error}</p>
      ) : result !== null ? (
        <div className="surface rounded-xl mt-6 p-6 text-center">
          <p className="text-xs text-zinc-400 uppercase tracking-wide mb-2">Result</p>
          <p className="text-3xl font-semibold text-white font-mono break-all">{result}</p>
        </div>
      ) : null}

      <div className="mt-8 pt-6 border-t border-zinc-800/60">
        <p className="text-xs text-zinc-400 uppercase tracking-wide mb-2">Supported</p>
        <p className="text-sm text-zinc-400">
          <code className="text-zinc-400">+ - * / // % **</code> and{" "}
          <code className="text-zinc-400">
            sin cos tan sqrt log abs round floor ceil factorial gcd lcm min max sum
          </code>
          . Constants: <code className="text-zinc-400">pi e tau inf</code>.
        </p>
      </div>
    </ToolPage>
  );
}
