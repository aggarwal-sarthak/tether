import DefineTool from "../../components/DefineTool";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Dictionary",
  "Look up a word's definition, synonyms, and antonyms. Free tool, no Discord bot required.",
  "/define"
);

export default function DefinePage() {
  return <DefineTool />;
}
