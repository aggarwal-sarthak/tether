import Changelog from "../../components/Changelog";
import { API_BASE } from "../../lib/api";
import { pageMetadata } from "../../lib/metadata";
import { getUpdates } from "../../lib/catalog";

export const dynamic = "force-static";

export const metadata = pageMetadata(
  "Changelog",
  "Every update posted for Tether, in order.",
  "/changelog",
  { alternates: { types: { "application/rss+xml": `${API_BASE}/updatelog/rss.xml` } } }
);

export default async function ChangelogPage() {
  const entries = await getUpdates();
  return <Changelog initial={entries} />;
}
