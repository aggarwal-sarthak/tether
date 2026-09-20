export const API_BASE: string =
  process.env.NEXT_PUBLIC_API_BASE || "https://fredricka-flintier-jenniffer.ngrok-free.dev";

export const SITE_URL = "https://tetherbot.pages.dev";

export const API_FETCH_OPTIONS = {
  headers: { "ngrok-skip-browser-warning": "true" },
};

export const DISCORD_CLIENT_ID = "756052319417925633";
export const SUPPORT_INVITE_URL = "https://discord.gg/5UqVvZj";
export const VOTE_URL = `https://top.gg/bot/${DISCORD_CLIENT_ID}/vote`;

export const INVITE_URL =
  `https://discord.com/oauth2/authorize?client_id=${DISCORD_CLIENT_ID}&permissions=8&redirect_uri=${encodeURIComponent(SUPPORT_INVITE_URL)}&integration_type=0&scope=bot+applications.commands`;

const STATE_KEY = "tether_oauth_state";
const RETURN_KEY = "tether_oauth_return";

export function dashboardCallbackUrl(): string {
  return `${window.location.origin}/dashboard/callback`;
}

/**
 * Builds the Discord authorize URL at click time, never at render.
 *
 * `state` has to be generated per attempt and stored in this tab before the
 * redirect. A prerendered href would bake one shared value into the static HTML
 * and store nothing, which is no protection at all.
 */
export function beginDiscordLogin(): string {
  const state = crypto.randomUUID();
  try {
    sessionStorage.setItem(STATE_KEY, state);
    sessionStorage.setItem(RETURN_KEY, window.location.pathname + window.location.search);
  } catch {
    /* storage blocked - the callback falls back to rejecting the sign-in */
  }
  const params = new URLSearchParams({
    client_id: DISCORD_CLIENT_ID,
    redirect_uri: dashboardCallbackUrl(),
    response_type: "code",
    scope: "identify",
    state,
  });
  return `https://discord.com/oauth2/authorize?${params.toString()}`;
}

/** Reads and clears the stored state, so a code can only be exchanged once. */
export function takeOauthState(): string | null {
  try {
    const state = sessionStorage.getItem(STATE_KEY);
    sessionStorage.removeItem(STATE_KEY);
    return state;
  } catch {
    return null;
  }
}

/**
 * Where to land after sign-in. Same-origin dashboard paths only: this value
 * survives a round trip through Discord, so it is treated as untrusted.
 */
export function takeReturnPath(): string {
  const fallback = "/dashboard";
  try {
    const path = sessionStorage.getItem(RETURN_KEY);
    sessionStorage.removeItem(RETURN_KEY);
    if (!path || !path.startsWith("/dashboard") || path.startsWith("//")) return fallback;
    if (path.startsWith("/dashboard/callback")) return fallback;
    return path;
  } catch {
    return fallback;
  }
}
