import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardStatusroleClient from "../../../../components/DashboardStatusroleClient";

export const metadata: Metadata = {
  title: "Status role - Tether",
  robots: { index: false },
};

export default function DashboardStatusrolePage() {
  return (
    <Suspense>
      <DashboardStatusroleClient />
    </Suspense>
  );
}
