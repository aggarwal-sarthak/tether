import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardSlowmodeClient from "../../../../components/DashboardSlowmodeClient";

export const metadata: Metadata = {
  title: "Adaptive slowmode - Tether",
  robots: { index: false },
};

export default function DashboardSlowmodePage() {
  return (
    <Suspense>
      <DashboardSlowmodeClient />
    </Suspense>
  );
}
