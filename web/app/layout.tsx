import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Inter, Space_Grotesk, JetBrains_Mono } from "next/font/google";
import { SITE_URL } from "../lib/api";
import "./globals.css";

// Three roles, minimum weights each. Mono earns its payload: command names are
// this product's primary noun and appear on nearly every page.
const inter = Inter({ subsets: ["latin"], variable: "--font-sans", weight: ["400", "500", "600"], display: "swap" });
const display = Space_Grotesk({ subsets: ["latin"], variable: "--font-display", weight: ["700"], display: "swap" });
// preload:false - next/font preloads root-layout fonts on every route, but
// mono only appears where commands do. It loads on demand instead; the text
// it sets is small and inline, so a late swap is imperceptible.
const mono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  weight: ["400"],
  display: "swap",
  preload: false,
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Tether - Discord Bot",
  description:
    "Tether - Server management, moderation, utility tools, and Valorant stats. Clean commands, reliable uptime, zero bloat.",
  alternates: { canonical: "/" },
  openGraph: {
    title: "Tether - Discord Bot",
    description: "Server management, done right. Moderation, utility tools, and Valorant stats in one bot.",
    type: "website",
    url: "/",
    images: [{ url: "/typhonbot.png", width: 1024, height: 1024 }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Tether - Discord Bot",
    description: "Server management, done right. Moderation, utility tools, and Valorant stats in one bot.",
    images: ["/typhonbot.png"],
  },
};

export const viewport: Viewport = {
  themeColor: "#0a0a0c",
  colorScheme: "dark",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${display.variable} ${mono.variable} font-sans`}>
      <head>
        <link id="dynamic-favicon" rel="icon" type="image/png" href="/typhonbot.png" />
        <link rel="apple-touch-icon" href="/typhonbot.png" />
        {/* .reveal starts at opacity-0 and is un-hidden by IntersectionObserver.
            Without JS that observer never runs, so the page would render blank. */}
        <noscript>
          <style>{`.reveal{opacity:1 !important;transform:none !important}`}</style>
        </noscript>
      </head>
      <body>
        <a href="#main" className="skip-link">Skip to content</a>
        {children}
      </body>
    </html>
  );
}
