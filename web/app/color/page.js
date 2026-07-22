import ColorTool from "../../components/ColorTool";

export const metadata = {
  title: "Color Preview - Tether",
  description: "Preview any color from a hex or rgb() value. Free tool, no Discord bot required.",
  openGraph: {
    title: "Color Preview - Tether",
    description: "Preview any color from a hex or rgb() value. Free tool, no Discord bot required.",
    url: "/color",
  },
};

export default function ColorPage() {
  return <ColorTool />;
}
