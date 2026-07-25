import { Palette, Calculator, QrCode, BookOpenText } from "lucide-react";

export const TOOLS = [
  { href: "/color", icon: Palette, name: "Color Preview", desc: "Preview a color from a hex or rgb() value.", cmd: "color" },
  { href: "/calc", icon: Calculator, name: "Calculator", desc: "Evaluate a math expression, trig and logs included.", cmd: "calc" },
  { href: "/qr", icon: QrCode, name: "QR Generator", desc: "Turn any text or URL into a QR code.", cmd: "qr" },
  { href: "/define", icon: BookOpenText, name: "Dictionary", desc: "Look up a word's definition, synonyms, and antonyms.", cmd: "define" },
];
