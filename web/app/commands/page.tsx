import { Suspense } from "react";
import CommandsClient from "./CommandsClient";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Commands",
  "Every Tether command, organized by module: admin, moderation, utility, and Valorant stats.",
  "/commands"
);

export default function CommandsPage() {
  return (
    <Suspense>
      <CommandsClient />
    </Suspense>
  );
}
