import CommandsClient from "./CommandsClient";

export const metadata = {
  title: "Commands - Tether",
  description: "Every Tether command, organized by module: admin, moderation, utility, and Valorant stats.",
  openGraph: {
    title: "Commands - Tether",
    description: "Every Tether command, organized by module: admin, moderation, utility, and Valorant stats.",
    url: "/commands",
  },
};

export default function CommandsPage() {
  return <CommandsClient />;
}
