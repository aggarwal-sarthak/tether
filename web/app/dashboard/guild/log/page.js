import { Suspense } from "react";
import DashboardLogClient from "../../../../components/DashboardLogClient";

export const metadata = {
  title: "Logging - Tether",
  robots: { index: false },
};

export default function DashboardLogPage() {
  return (
    <Suspense>
      <DashboardLogClient />
    </Suspense>
  );
}
