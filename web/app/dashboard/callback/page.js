import { Suspense } from "react";
import DashboardCallbackClient from "../../../components/DashboardCallbackClient";

export const metadata = {
  title: "Signing in - Tether",
  robots: { index: false },
};

export default function DashboardCallbackPage() {
  return (
    <Suspense>
      <DashboardCallbackClient />
    </Suspense>
  );
}
