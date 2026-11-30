"use client";

import { useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { safeNextPath } from "@/lib/safe-next";

export function LoginButton({ next }: { next: string | null }) {
  const [busy, setBusy] = useState(false);
  async function signIn() {
    setBusy(true);
    const redirectTo = `${window.location.origin}/auth/callback?next=${encodeURIComponent(safeNextPath(next))}`;
    const { error } = await createClient().auth.signInWithOAuth({ provider: "google", options: { redirectTo } });
    if (error) setBusy(false);
  }
  return (
    <button
      onClick={signIn}
      disabled={busy}
      className="rounded-full bg-accent px-6 py-3 font-semibold text-on-accent disabled:opacity-60"
    >
      {busy ? "이동 중…" : "Google로 계속하기"}
    </button>
  );
}
