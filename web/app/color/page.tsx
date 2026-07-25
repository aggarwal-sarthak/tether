import ColorTool from "../../components/ColorTool";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Color Preview",
  "Preview any color from a hex or rgb() value. Free tool, no Discord bot required.",
  "/color"
);

export default function ColorPage() {
  return <ColorTool />;
}
