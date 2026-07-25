import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardPrefixClient from "../../../../components/DashboardPrefixClient";

export const metadata: Metadata = {
  title: "Prefix - Tether",
  robots: { index: false },
};

export default function DashboardPrefixPage() {
  return (
    <Suspense>
      <DashboardPrefixClient />
    </Suspense>
  );
}
