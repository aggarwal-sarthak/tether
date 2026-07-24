import DashboardClient from "../../components/DashboardClient";

export const metadata = {
  title: "Dashboard - Tether",
  description: "Sign in with Discord to configure Tether per server.",
  robots: { index: false },
};

export default function DashboardPage() {
  return <DashboardClient />;
}
