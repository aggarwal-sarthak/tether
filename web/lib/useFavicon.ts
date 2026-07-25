"use client";

import { useEffect } from "react";

export function useFavicon(avatarUrl: string | null | undefined): void {
  useEffect(() => {
    if (!avatarUrl) return;
    const favicon = document.getElementById("dynamic-favicon");
    favicon?.setAttribute("type", "image/png");
    favicon?.setAttribute("href", avatarUrl);
  }, [avatarUrl]);
}
