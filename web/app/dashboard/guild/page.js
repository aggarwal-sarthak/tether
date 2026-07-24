import { Suspense } from "react";
import DashboardGuildClient from "../../../components/DashboardGuildClient";

export const metadata = {
  title: "Server config - Tether",
  robots: { index: false },
};

export default function DashboardGuildPage() {
  return (
    <Suspense>
      <DashboardGuildClient />
    </Suspense>
  );
}
