export const dynamic = "force-static";

const BASE_URL = "https://tetherbot.pages.dev";

export default function robots() {
  return {
    rules: { userAgent: "*", allow: "/", disallow: "/dashboard" },
    sitemap: `${BASE_URL}/sitemap.xml`,
  };
}
