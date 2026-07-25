import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardStickyClient from "../../../../components/DashboardStickyClient";

export const metadata: Metadata = {
  title: "Sticky messages - Tether",
  robots: { index: false },
};

export default function DashboardStickyPage() {
  return (
    <Suspense>
      <DashboardStickyClient />
    </Suspense>
  );
}
