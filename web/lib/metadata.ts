import type { Metadata } from "next";

export function pageMetadata(title: string, description: string, path: string, extra?: Metadata): Metadata {
  const fullTitle = `${title} - Tether`;
  return {
    title: fullTitle,
    description,
    openGraph: { title: fullTitle, description, url: path },
    ...extra,
  };
}
