"use client";

import { beginDiscordLogin } from "../lib/api";

/**
 * A button, not a link: the authorize URL carries a per-attempt `state` that
 * must be generated and stored at click time. See beginDiscordLogin.
 */
export default function SignInButton({ className = "btn-primary btn-md" }: { className?: string }) {
  return (
    <button type="button" onClick={() => window.location.assign(beginDiscordLogin())} className={className}>
      Sign in with Discord
    </button>
  );
}
