export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "https://fredricka-flintier-jenniffer.ngrok-free.dev";

export const API_FETCH_OPTIONS = {
  headers: { "ngrok-skip-browser-warning": "true" },
};

export const INVITE_URL =
  "https://discord.com/oauth2/authorize?client_id=756052319417925633&permissions=8&redirect_uri=https%3A%2F%2Fdiscord.gg%2F5UqVvZj&integration_type=0&scope=bot+applications.commands";
