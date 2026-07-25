import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Inter, Sora } from "next/font/google";
import { SITE_URL } from "../lib/api";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-sans", weight: ["300", "400", "500", "600", "700"] });
const sora = Sora({ subsets: ["latin"], variable: "--font-display", weight: ["600", "700", "800"] });

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Tether - Discord Bot",
  description:
    "Tether - Server management, moderation, utility tools, and Valorant stats. Clean commands, reliable uptime, zero bloat.",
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
  themeColor: "#000000",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${sora.variable} font-sans`}>
      <head>
        <link id="dynamic-favicon" rel="icon" type="image/png" href="/typhonbot.png" />
        <link rel="apple-touch-icon" href="/typhonbot.png" />
      </head>
      <body className="bg-black text-white overflow-x-hidden">{children}</body>
    </html>
  );
}
