import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardGuildClient from "../../../../components/DashboardGuildClient";

export const metadata: Metadata = {
  title: "Modules & commands - Tether",
  robots: { index: false },
};

export default function DashboardModulesPage() {
  return (
    <Suspense>
      <DashboardGuildClient />
    </Suspense>
  );
}
