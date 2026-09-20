import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardAuditClient from "../../../../components/DashboardAuditClient";

export const metadata: Metadata = {
  title: "Audit log - Tether",
  robots: { index: false },
};

export default function DashboardAuditPage() {
  return (
    <Suspense>
      <DashboardAuditClient />
    </Suspense>
  );
}
