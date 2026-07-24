import ChangelogClient from "../../components/ChangelogClient";
import { API_BASE } from "../../lib/api";

export const metadata = {
  title: "Changelog - Tether",
  description: "Every update posted for Tether, in order.",
  openGraph: {
    title: "Changelog - Tether",
    description: "Every update posted for Tether, in order.",
    url: "/changelog",
  },
  alternates: {
    types: { "application/rss+xml": `${API_BASE}/updatelog/rss.xml` },
  },
};

export default function ChangelogPage() {
  return <ChangelogClient />;
}
