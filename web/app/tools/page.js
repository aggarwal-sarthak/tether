import { Palette, Calculator, QrCode, BookOpenText } from "lucide-react";
import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";

export const metadata = {
  title: "Free Tools - Tether",
  description: "Color preview, calculator, QR generator, and dictionary. Free tools mirroring Tether's real commands, no Discord bot required.",
  openGraph: {
    title: "Free Tools - Tether",
    description: "Color preview, calculator, QR generator, and dictionary. Free tools mirroring Tether's real commands, no Discord bot required.",
    url: "/tools",
  },
};

const TOOLS = [
  { href: "/color", icon: Palette, name: "Color Preview", desc: "Preview a color from a hex or rgb() value.", cmd: "/color" },
  { href: "/calc", icon: Calculator, name: "Calculator", desc: "Evaluate a math expression, trig and logs included.", cmd: "/calc" },
  { href: "/qr", icon: QrCode, name: "QR Generator", desc: "Turn any text or URL into a QR code.", cmd: "/qr" },
  { href: "/define", icon: BookOpenText, name: "Dictionary", desc: "Look up a word's definition, synonyms, and antonyms.", cmd: "/define" },
];

export default function ToolsPage() {
  return (
    <>
      <Navbar active="tools" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-4xl mx-auto">
            <p className="eyebrow">Free tools</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Same tools, no bot required.</h1>
            <p className="text-lg text-zinc-400 max-w-xl mb-14">
              Each one mirrors a real Tether command. Use them here, or run the command directly in Discord.
            </p>

            <div className="grid sm:grid-cols-2 gap-4">
              {TOOLS.map((tool) => (
                <a key={tool.href} href={tool.href} className="surface rounded-xl p-6 block">
                  <tool.icon className="w-5 h-5 text-brand mb-4" strokeWidth={2} aria-hidden="true" />
                  <h2 className="text-lg font-semibold text-white mb-1">{tool.name}</h2>
                  <p className="text-sm text-zinc-400 mb-3">{tool.desc}</p>
                  <code className="text-xs text-zinc-400">{tool.cmd}</code>
                </a>
              ))}
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
