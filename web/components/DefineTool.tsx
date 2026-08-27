"use client";

import { useState, type FormEvent } from "react";
import { BookOpenText, Search } from "lucide-react";
import ToolPage from "./ToolPage";
import EmptyState from "./EmptyState";

const DICT_URL = "https://api.dictionaryapi.dev/api/v2/entries/en";

interface Definition { definition: string; example?: string }
interface Meaning {
  partOfSpeech: string;
  definitions?: Definition[];
  synonyms?: string[];
  antonyms?: string[];
}
interface DictionaryEntry {
  word: string;
  phonetic?: string;
  phonetics?: { text?: string }[];
  meanings?: Meaning[];
}

type Status = "idle" | "loading" | "not-found" | "error" | "done";

function WordList({ label, words }: { label: string; words: string[] }) {
  return (
    <div className="mt-3 flex flex-wrap items-baseline gap-x-2 gap-y-1">
      <span className="text-xs font-semibold uppercase tracking-wider text-ink-3">{label}</span>
      <ul className="flex flex-wrap gap-1">
        {words.slice(0, 8).map((w) => (
          <li key={w} className="rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink-2">
            {w}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function DefineTool() {
  const [word, setWord] = useState("");
  const [queried, setQueried] = useState("");
  const [entries, setEntries] = useState<DictionaryEntry[] | null>(null);
  const [status, setStatus] = useState<Status>("idle");

  async function lookup(e: FormEvent) {
    e.preventDefault();
    const query = word.trim().toLowerCase();
    if (!query) return;

    setStatus("loading");
    setQueried(query);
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
      setEntries(await res.json());
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  return (
    <ToolPage
      cmd="define"
      title="Dictionary"
      description={<>Look up a word&apos;s definition, pronunciation, synonyms, and antonyms.</>}
    >
      <form onSubmit={lookup}>
        <label htmlFor="define-input" className="label">Word</label>
        <div className="flex gap-2">
          <input
            id="define-input"
            type="text"
            value={word}
            onChange={(e) => setWord(e.target.value)}
            placeholder="serendipity"
            spellCheck={false}
            autoComplete="off"
            className="field h-11 flex-1 px-4"
          />
          <button type="submit" disabled={status === "loading" || !word.trim()} className="btn-primary btn-md shrink-0">
            <Search className="h-4 w-4" aria-hidden="true" />
            Look up
          </button>
        </div>
      </form>

      <div className="mt-6">
        {status === "idle" && (
          <p className="hint mt-0">Definitions come from dictionaryapi.dev, a free public dictionary.</p>
        )}

        {status === "loading" && (
          <div className="space-y-3" aria-busy="true" aria-label="Looking up">
            <div className="skeleton h-28" />
            <div className="skeleton h-20" />
          </div>
        )}

        {status === "not-found" && (
          <EmptyState
            icon={BookOpenText}
            title="No definition found"
            message={`We couldn't find an entry for "${queried}". Check the spelling and try again.`}
          />
        )}

        {status === "error" && (
          <p className="msg-error" role="alert">
            <span className="text-ink">The dictionary service didn&apos;t respond. Try again in a moment.</span>
          </p>
        )}

        {status === "done" && entries && (
          <div className="space-y-4">
            {entries.map((entry, i) => {
              const phonetic = entry.phonetic || entry.phonetics?.find((p) => p.text)?.text;
              return (
                <article key={i} className="card overflow-hidden">
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-line px-5 py-3.5">
                    <h2 className="font-display text-xl font-bold capitalize text-ink">{entry.word}</h2>
                    {phonetic && <span className="font-mono text-[13px] text-ink-3">{phonetic}</span>}
                  </div>

                  <div className="divide-y divide-line-soft">
                    {entry.meanings?.map((meaning, mi) => (
                      <div key={mi} className="px-5 py-4">
                        <p className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-brand">
                          {meaning.partOfSpeech}
                        </p>
                        <ol className="space-y-2">
                          {meaning.definitions?.slice(0, 4).map((def, di) => (
                            <li key={di} className="flex gap-2.5 text-sm">
                              <span className="shrink-0 font-mono text-xs text-ink-3">{di + 1}</span>
                              <span className="min-w-0">
                                <span className="text-ink-2">{def.definition}</span>
                                {def.example && (
                                  <span className="mt-1 block border-l-2 border-line pl-2.5 text-[13px] italic text-ink-3">
                                    {def.example}
                                  </span>
                                )}
                              </span>
                            </li>
                          ))}
                        </ol>
                        {meaning.synonyms && meaning.synonyms.length > 0 && (
                          <WordList label="Synonyms" words={meaning.synonyms} />
                        )}
                        {meaning.antonyms && meaning.antonyms.length > 0 && (
                          <WordList label="Antonyms" words={meaning.antonyms} />
                        )}
                      </div>
                    ))}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </ToolPage>
  );
}
