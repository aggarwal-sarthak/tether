import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardAliasClient from "../../../../components/DashboardAliasClient";

export const metadata: Metadata = {
  title: "Aliases - Tether",
  robots: { index: false },
};

export default function DashboardAliasPage() {
  return (
    <Suspense>
      <DashboardAliasClient />
    </Suspense>
  );
}
