import { API_BASE, API_FETCH_OPTIONS } from "./api";
import type { CatalogCommand, UpdateEntry } from "./types";

/*
 * Fetched at BUILD time, not in the browser.
 *
 * The command catalogue and the changelog are this site's only real indexable
 * content. Fetched from the client they render into an empty document, which is
 * what a crawler stores. Baking them into the static HTML is the whole point.
 *
 * These throw rather than falling back to []: a build that silently ships an
 * empty /commands is worse than a build that fails, because nothing downstream
 * reports it.
 */

async function getJson<T>(path: string): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, API_FETCH_OPTIONS);
  if (!res.ok) {
    throw new Error(
      `Build-time fetch failed: ${url} returned ${res.status}.\n` +
        `Set NEXT_PUBLIC_API_BASE to a reachable API before building, or /commands and /changelog ship empty and unindexable.`
    );
  }
  return res.json() as Promise<T>;
}

export function getCatalog(): Promise<CatalogCommand[]> {
  return getJson<CatalogCommand[]>("/commands");
}

export function getUpdates(): Promise<UpdateEntry[]> {
  return getJson<UpdateEntry[]>("/updatelog/history");
}
