"use client";

import { useCallback, useEffect, useState } from "react";
import { getSession, clearSession } from "./session";
import { API_BASE, API_FETCH_OPTIONS } from "./api";
import type { Session } from "./types";

export function useSession() {
  const [session, setSessionState] = useState<Session | null | undefined>(undefined);

  useEffect(() => {
    setSessionState(getSession());
  }, []);

  const authedFetch = useCallback(
    async (path: string, init?: RequestInit): Promise<Response> => {
      if (!session?.token) throw new Error("Not signed in.");
      const res = await fetch(`${API_BASE}${path}`, {
        ...init,
        headers: { ...API_FETCH_OPTIONS.headers, ...init?.headers, Authorization: `Bearer ${session.token}` },
      });
      if (res.status === 401) {
        clearSession();
        setSessionState(null);
      }
      return res;
    },
    [session]
  );

  function signOut() {
    clearSession();
    setSessionState(null);
  }

  return { session, authedFetch, signOut };
}
