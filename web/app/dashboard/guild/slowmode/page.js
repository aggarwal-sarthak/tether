import { Suspense } from "react";
import DashboardSlowmodeClient from "../../../../components/DashboardSlowmodeClient";

export const metadata = {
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
