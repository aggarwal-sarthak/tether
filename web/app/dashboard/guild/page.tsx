import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardOverviewClient from "../../../components/DashboardOverviewClient";

export const metadata: Metadata = {
  title: "Server overview - Tether",
  robots: { index: false },
};

export default function DashboardGuildPage() {
  return (
    <Suspense>
      <DashboardOverviewClient />
    </Suspense>
  );
}
