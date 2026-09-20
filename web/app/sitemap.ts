import type { MetadataRoute } from "next";
import { SITE_URL } from "../lib/api";
import { getCatalog } from "../lib/catalog";

export const dynamic = "force-static";

const PAGES = ["", "/commands", "/changelog", "/privacy", "/terms", "/tools", "/color", "/calc", "/qr", "/define"];

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const lastModified = new Date();
  const commands = await getCatalog();
  return [
    ...PAGES.map((path) => ({ url: `${SITE_URL}${path}`, lastModified })),
    ...commands.map((c) => ({ url: `${SITE_URL}/commands/${c.name}`, lastModified })),
  ];
}
