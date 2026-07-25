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

export function dashboardCallbackUrl(): string {
  return `${window.location.origin}/dashboard/callback`;
}

export function dashboardLoginUrl(): string {
  const params = new URLSearchParams({
    client_id: DISCORD_CLIENT_ID,
    redirect_uri: dashboardCallbackUrl(),
    response_type: "code",
    scope: "identify",
  });
  return `https://discord.com/oauth2/authorize?${params.toString()}`;
}
