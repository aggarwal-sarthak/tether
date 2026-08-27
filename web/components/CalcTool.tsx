"use client";

import { useMemo, useState } from "react";
import ToolPage from "./ToolPage";
import { safeEval, formatResult } from "../lib/calc";

const TOKENS = {
  Operators: ["+", "-", "*", "/", "//", "%", "**"],
  Functions: ["sin", "cos", "tan", "sqrt", "log", "abs", "round", "floor", "ceil", "factorial", "gcd", "lcm", "min", "max", "sum"],
  Constants: ["pi", "e", "tau", "inf"],
};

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
      cmd="calc"
      title="Calculator"
      description={<>Evaluate a maths expression. Results update as you type.</>}
    >
      <label htmlFor="calc-input" className="label">Expression</label>
      <input
        id="calc-input"
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="sin(pi / 2) * 10"
        spellCheck={false}
        autoComplete="off"
        aria-invalid={!!error}
        className="field h-12 px-4 font-mono"
      />

      {/* One result slot that changes state, rather than a card appearing and
          disappearing and shifting everything below it. */}
      <div className="card mt-4 px-5 py-6 text-center">
        {error ? (
          <p className="font-mono text-sm text-danger" role="alert">{error}</p>
        ) : result !== null ? (
          <>
            <p className="mb-2 text-xs font-medium uppercase tracking-wider text-ink-3">Result</p>
            <output className="block break-all font-mono text-3xl font-medium tabular-nums text-ink">{result}</output>
          </>
        ) : (
          <p className="text-sm text-ink-3">Type an expression to evaluate it.</p>
        )}
      </div>

      <div className="mt-8 space-y-4 border-t border-line-soft pt-6">
        {Object.entries(TOKENS).map(([group, tokens]) => (
          <div key={group}>
            <p className="mb-2 text-xs font-medium uppercase tracking-wider text-ink-3">{group}</p>
            <ul className="flex flex-wrap gap-1.5">
              {tokens.map((t) => (
                <li key={t} className="rounded border border-line bg-surface-2 px-2 py-1 font-mono text-xs text-ink-2">
                  {t}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </ToolPage>
  );
}
