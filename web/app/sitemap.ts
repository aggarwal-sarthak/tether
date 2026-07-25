import type { MetadataRoute } from "next";
import { SITE_URL } from "../lib/api";

export const dynamic = "force-static";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", "/commands", "/changelog", "/privacy", "/terms", "/tools", "/color", "/calc", "/qr", "/define"].map((path) => ({
    url: `${SITE_URL}${path}`,
    lastModified: new Date(),
  }));
}
