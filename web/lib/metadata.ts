import type { Metadata } from "next";

export const OG_IMAGE = { url: "/typhonbot.png", width: 1024, height: 1024 };

export function pageMetadata(title: string, description: string, path: string, extra?: Metadata): Metadata {
  const fullTitle = `${title} - Tether`;
  const { alternates, ...rest } = extra ?? {};
  return {
    title: fullTitle,
    description,
    alternates: { canonical: path, ...alternates },
    openGraph: {
      title: fullTitle,
      description,
      type: "website",
      url: path,
      images: [OG_IMAGE],
    },
    twitter: {
      card: "summary_large_image",
      title: fullTitle,
      description,
      images: [OG_IMAGE.url],
    },
    ...rest,
  };
}
