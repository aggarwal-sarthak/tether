import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardAutonickClient from "../../../../components/DashboardAutonickClient";

export const metadata: Metadata = {
  title: "Autonick - Tether",
  robots: { index: false },
};

export default function DashboardAutonickPage() {
  return (
    <Suspense>
      <DashboardAutonickClient />
    </Suspense>
  );
}
