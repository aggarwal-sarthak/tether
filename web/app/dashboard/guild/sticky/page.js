import { Suspense } from "react";
import DashboardStickyClient from "../../../../components/DashboardStickyClient";

export const metadata = {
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
