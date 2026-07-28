"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { API_BASE, API_FETCH_OPTIONS, dashboardCallbackUrl } from "../lib/api";
import { setSession } from "../lib/session";

export default function DashboardCallbackClient() {
  const params = useSearchParams();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const code = params.get("code");
    if (params.get("error")) {
      setError("Discord sign-in was cancelled.");
      return;
    }
    if (!code) {
      setError("Missing authorization code.");
      return;
    }

    fetch(`${API_BASE}/oauth/token`, {
      method: "POST",
      headers: { ...API_FETCH_OPTIONS.headers, "Content-Type": "application/json" },
      body: JSON.stringify({ code, redirect_uri: dashboardCallbackUrl() }),
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error())))
      .then((data) => {
        setSession(data);
        window.location.replace("/dashboard");
      })
      .catch(() => setError("Sign-in failed. Try again."));
  }, [params]);

  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8 text-center">
          <p className="text-sm text-zinc-400 inline-flex items-center gap-2">
            {!error && (
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-brand opacity-75" />
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-brand" />
              </span>
            )}
            {error ?? "Signing you in..."}
          </p>
          {error && (
            <a href="/dashboard" className="btn-primary px-6 py-3 font-medium inline-block mt-6">
              Back to dashboard
            </a>
          )}
        </section>
      </main>
      <Footer />
    </>
  );
}
