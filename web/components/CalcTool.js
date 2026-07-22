"use client";

import { useMemo, useState } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { INVITE_URL } from "../lib/api";
import { safeEval, formatResult } from "../lib/calc";

export default function CalcTool() {
  const [input, setInput] = useState("sqrt(144) + 2 ** 5");

  const { result, error } = useMemo(() => {
    if (!input.trim()) return { result: null, error: null };
    try {
      return { result: formatResult(safeEval(input)), error: null };
    } catch (e) {
      return { result: null, error: e.message };
    }
  }, [input]);

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-lg mx-auto">
            <p className="eyebrow">Free tool</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Calculator</h1>
            <p className="text-zinc-400 mb-10">
              Evaluate a math expression. The same evaluator runs as{" "}
              <code className="text-brand">/calc</code> in Discord.
            </p>

            <label htmlFor="calc-input" className="sr-only">Math expression</label>
            <input
              id="calc-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="sin(pi / 2) * 10"
              spellCheck={false}
              className="w-full bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm font-mono focus:outline-none focus:border-zinc-600 transition-colors"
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
                <code className="text-zinc-300">+ - * / // % **</code> and{" "}
                <code className="text-zinc-300">
                  sin cos tan sqrt log abs round floor ceil factorial gcd lcm min max sum
                </code>
                . Constants: <code className="text-zinc-300">pi e tau inf</code>.
              </p>
            </div>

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
