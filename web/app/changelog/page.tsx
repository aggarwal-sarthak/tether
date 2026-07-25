import ChangelogClient from "../../components/ChangelogClient";
import { API_BASE } from "../../lib/api";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Changelog",
  "Every update posted for Tether, in order.",
  "/changelog",
  { alternates: { types: { "application/rss+xml": `${API_BASE}/updatelog/rss.xml` } } }
);

export default function ChangelogPage() {
  return <ChangelogClient />;
}
