import { Suspense } from "react";
import DashboardAutonickClient from "../../../../components/DashboardAutonickClient";

export const metadata = {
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
