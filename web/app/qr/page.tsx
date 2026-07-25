import QrTool from "../../components/QrTool";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "QR Code Generator",
  "Turn any text or URL into a QR code. Free tool, no Discord bot required.",
  "/qr"
);

export default function QrPage() {
  return <QrTool />;
}
