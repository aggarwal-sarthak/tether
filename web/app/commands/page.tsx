import { Suspense } from "react";
import CommandsClient from "./CommandsClient";
import { pageMetadata } from "../../lib/metadata";
import { getCatalog } from "../../lib/catalog";

export const dynamic = "force-static";

export const metadata = pageMetadata(
  "Commands",
  "Every Tether command, organized by module: admin, moderation, utility, and Valorant stats.",
  "/commands"
);

export default async function CommandsPage() {
  const commands = await getCatalog();
  return (
    <Suspense>
      <CommandsClient initial={commands} />
    </Suspense>
  );
}
