import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardCopyClient from "../../../../components/DashboardCopyClient";

export const metadata: Metadata = {
  title: "Copy settings - Tether",
  robots: { index: false },
};

export default function DashboardCopyPage() {
  return (
    <Suspense>
      <DashboardCopyClient />
    </Suspense>
  );
}
