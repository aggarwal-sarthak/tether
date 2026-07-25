import type { Metadata } from "next";
import { Suspense } from "react";
import DashboardGuildClient from "../../../components/DashboardGuildClient";

export const metadata: Metadata = {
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
