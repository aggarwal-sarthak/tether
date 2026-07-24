export const dynamic = "force-static";

const BASE_URL = "https://tetherbot.pages.dev";

export default function sitemap() {
  return ["", "/commands", "/changelog", "/privacy", "/terms", "/tools", "/color", "/calc", "/qr", "/define"].map((path) => ({
    url: `${BASE_URL}${path}`,
    lastModified: new Date(),
  }));
}
