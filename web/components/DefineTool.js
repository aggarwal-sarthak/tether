"use client";

import { useState } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { INVITE_URL } from "../lib/api";

const DICT_URL = "https://api.dictionaryapi.dev/api/v2/entries/en";

export default function DefineTool() {
  const [word, setWord] = useState("");
  const [entries, setEntries] = useState(null);
  const [status, setStatus] = useState("idle");

  async function lookup(e) {
    e.preventDefault();
    const query = word.trim().toLowerCase();
    if (!query) return;

    setStatus("loading");
    setEntries(null);

    try {
      const res = await fetch(`${DICT_URL}/${encodeURIComponent(query)}`);
      if (res.status === 404) {
        setStatus("not-found");
        return;
      }
      if (!res.ok) {
        setStatus("error");
        return;
      }
      const data = await res.json();
      setEntries(data);
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-lg mx-auto">
            <p className="eyebrow">Free tool</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Dictionary</h1>
            <p className="text-zinc-400 mb-10">
              Look up a word. The same lookup runs as <code className="text-brand">/define</code> in Discord.
            </p>

            <form onSubmit={lookup} className="flex gap-2">
              <label htmlFor="define-input" className="sr-only">Word</label>
              <input
                id="define-input"
                type="text"
                value={word}
                onChange={(e) => setWord(e.target.value)}
                placeholder="serendipity"
                spellCheck={false}
                className="flex-1 bg-zinc-950 border border-zinc-800 text-white rounded-md px-4 py-3 text-sm focus:outline-none focus:border-zinc-600 transition-colors"
              />
              <button type="submit" className="btn-primary px-5 rounded-md font-medium text-sm shrink-0">
                Look up
              </button>
            </form>

            {status === "loading" && <p className="mt-8 text-sm text-zinc-400">Looking up...</p>}
            {status === "not-found" && (
              <p className="mt-8 text-sm text-zinc-400">No definition found for &ldquo;{word.trim()}&rdquo;.</p>
            )}
            {status === "error" && (
              <p className="mt-8 text-sm text-red-400">Lookup failed. Try again in a moment.</p>
            )}

            {status === "done" && entries && (
              <div className="mt-8 space-y-6">
                {entries.map((entry, i) => {
                  const phonetic = entry.phonetic || entry.phonetics?.find((p) => p.text)?.text;
                  return (
                    <div key={i} className="surface rounded-xl p-6">
                      <div className="flex items-baseline gap-2 mb-4">
                        <h2 className="text-xl font-semibold text-white capitalize">{entry.word}</h2>
                        {phonetic && <span className="text-sm text-zinc-400 font-mono">{phonetic}</span>}
                      </div>

                      {entry.meanings?.map((meaning, mi) => (
                        <div key={mi} className={mi > 0 ? "mt-5 pt-5 border-t border-zinc-800/60" : ""}>
                          <p className="text-xs text-brand uppercase tracking-wide mb-2">{meaning.partOfSpeech}</p>
                          <ol className="space-y-1.5 list-decimal list-inside">
                            {meaning.definitions?.slice(0, 4).map((def, di) => (
                              <li key={di} className="text-sm text-zinc-300">
                                {def.definition}
                                {def.example && (
                                  <span className="block text-zinc-500 italic mt-0.5 ml-5">"{def.example}"</span>
                                )}
                              </li>
                            ))}
                          </ol>
                          {meaning.synonyms?.length > 0 && (
                            <p className="text-xs text-zinc-400 mt-3">
                              <span className="text-zinc-300">Synonyms:</span>{" "}
                              {meaning.synonyms.slice(0, 8).join(", ")}
                            </p>
                          )}
                          {meaning.antonyms?.length > 0 && (
                            <p className="text-xs text-zinc-400 mt-1">
                              <span className="text-zinc-300">Antonyms:</span>{" "}
                              {meaning.antonyms.slice(0, 8).join(", ")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  );
                })}
              </div>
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
