import QrTool from "../../components/QrTool";

export const metadata = {
  title: "QR Code Generator - Tether",
  description: "Turn any text or URL into a QR code. Free tool, no Discord bot required.",
  openGraph: {
    title: "QR Code Generator - Tether",
    description: "Turn any text or URL into a QR code. Free tool, no Discord bot required.",
    url: "/qr",
  },
};

export default function QrPage() {
  return <QrTool />;
}
