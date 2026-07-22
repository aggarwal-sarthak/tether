import DefineTool from "../../components/DefineTool";

export const metadata = {
  title: "Dictionary - Tether",
  description: "Look up a word's definition, synonyms, and antonyms. Free tool, no Discord bot required.",
  openGraph: {
    title: "Dictionary - Tether",
    description: "Look up a word's definition, synonyms, and antonyms. Free tool, no Discord bot required.",
    url: "/define",
  },
};

export default function DefinePage() {
  return <DefineTool />;
}
