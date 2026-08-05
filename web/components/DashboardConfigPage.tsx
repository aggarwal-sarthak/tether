import type { ReactNode } from "react";
import { ArrowLeft } from "lucide-react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import type { Session } from "../lib/types";

interface DashboardConfigPageProps {
  title: string;
  description: ReactNode;
  guildId: string | null;
  session: Session | null | undefined;
  error: string | null;
  loading: boolean;
  maxWidth?: string;
  children: ReactNode;
}

export default function DashboardConfigPage({
  title,
  description,
  guildId,
  session,
  error,
  loading,
  maxWidth = "max-w-2xl",
  children,
}: DashboardConfigPageProps) {
  return (
    <>
      <Navbar active="dashboard" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className={`${maxWidth} mx-auto`}>
            <a
              href={`/dashboard/guild?id=${guildId}`}
              className="text-sm text-zinc-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to server config
            </a>
            <p className="eyebrow">Dashboard</p>
            <h1 className="h1-page">{title}</h1>
            <p className="text-zinc-400 mb-10">{description}</p>

            {session === null && (
              <p className="text-sm text-zinc-400">
                <a href="/dashboard" className="text-brand hover:underline">Sign in</a> to manage this server.
              </p>
            )}
            {session?.token && !guildId && (
              <p className="text-sm text-red-400 mb-6">
                No server selected. <a href="/dashboard" className="text-brand hover:underline">Choose a server</a>.
              </p>
            )}
            {error && <p className="text-sm text-red-400 mb-6">{error}</p>}
            {session?.token && guildId && loading && !error && (
              <div className="space-y-3" aria-label="Loading">
                <div className="skeleton h-14 rounded-lg" />
                <div className="skeleton h-14 rounded-lg" />
                <div className="skeleton h-14 rounded-lg w-2/3" />
              </div>
            )}

            {children}
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
