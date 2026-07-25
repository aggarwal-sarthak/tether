"use client";

import { useEffect, useState } from "react";
import { useSession } from "./useSession";

export function useGuildConfig<T>(guildId: string | null, endpoint: string, errorMessage: string) {
  const { session, authedFetch } = useSession();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!session?.token || !guildId) return;
    authedFetch(`/dashboard/guilds/${guildId}/${endpoint}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(errorMessage))))
      .then(setData)
      .catch((e) => setError(e.message));
  }, [session, guildId, authedFetch, endpoint, errorMessage]);

  async function postConfig(body: Record<string, unknown>) {
    const res = await authedFetch(`/dashboard/guilds/${guildId}/${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error((await res.text()) || "That didn't work.");
  }

  return { session, authedFetch, data, setData, error, setError, postConfig };
}
