"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Loader2 } from "lucide-react";
import { Wordmark } from "./Navbar";
import { API_BASE, API_FETCH_OPTIONS, dashboardCallbackUrl, takeOauthState, takeReturnPath } from "../lib/api";
import { setSession, StorageBlockedError } from "../lib/session";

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

    // Login CSRF: only exchange a code this tab actually asked for.
    const expected = takeOauthState();
    if (!expected || params.get("state") !== expected) {
      setError("This sign-in couldn't be verified. Start again from the dashboard.");
      return;
    }
    const returnTo = takeReturnPath();

    fetch(`${API_BASE}/oauth/token`, {
      method: "POST",
      headers: { ...API_FETCH_OPTIONS.headers, "Content-Type": "application/json" },
      body: JSON.stringify({ code, redirect_uri: dashboardCallbackUrl() }),
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error())))
      .then((data) => {
        setSession(data);
        window.location.replace(returnTo);
      })
      .catch((e) =>
        setError(
          e instanceof StorageBlockedError
            ? "Your browser is blocking site storage, which Tether needs to keep you signed in. Allow storage for this site, or leave private browsing, and try again."
            : "Sign-in failed. Try again."
        )
      );
  }, [params]);

  return (
    <main id="main" className="flex min-h-screen items-center justify-center page-x py-16">
      <div className="w-full max-w-sm text-center">
        <div className="mb-8 flex justify-center">
          <Wordmark />
        </div>
        <div className="card p-8">
          {error ? (
            <>
              <h1 className="font-display text-lg font-bold text-ink">Sign-in didn&apos;t complete</h1>
              <p className="mb-6 mt-2 text-sm text-ink-2" role="alert">
                {error}
              </p>
              <Link prefetch={false} href="/dashboard" className="btn-primary btn-md">
                Back to dashboard
              </Link>
            </>
          ) : (
            <p className="inline-flex items-center gap-2.5 text-sm text-ink-2" role="status">
              <Loader2 className="h-4 w-4 animate-spin text-brand" aria-hidden="true" />
              Signing you in&hellip;
            </p>
          )}
        </div>
      </div>
    </main>
  );
}
