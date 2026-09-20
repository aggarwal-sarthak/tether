import type { Session } from "./types";

const KEY = "tether_session";

/** Thrown when the browser refuses to persist a session (private mode, blocked storage). */
export class StorageBlockedError extends Error {
  constructor() {
    super("Session storage is unavailable.");
    this.name = "StorageBlockedError";
  }
}

export function getSession(): Session | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const session = JSON.parse(raw) as Session;
    // An expired token would render the whole dashboard, then snap to
    // signed-out on the first 401. Treat it as absent up front instead.
    if (session.expires_at && Date.now() >= session.expires_at) {
      clearSession();
      return null;
    }
    return session;
  } catch {
    return null;
  }
}

export function setSession(session: Session & { expires_in?: number }): void {
  const { expires_in, ...rest } = session;
  const stored: Session = expires_in
    ? { ...rest, expires_at: Date.now() + expires_in * 1000 }
    : rest;
  try {
    window.localStorage.setItem(KEY, JSON.stringify(stored));
  } catch {
    throw new StorageBlockedError();
  }
}

export function clearSession(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* nothing was stored in the first place */
  }
}
