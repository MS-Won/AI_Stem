"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";

/** Pro 요청 처리 표시(처리 전 ↔ 처리함). */
export function ProStatus({ id, status }: { id: number; status: "new" | "done" }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const next = status === "new" ? "done" : "new";
  return (
    <button
      type="button"
      className="chip"
      disabled={busy}
      onClick={async () => {
        setBusy(true);
        await createClient().rpc("admin_set_pro_status", { p_id: id, p_status: next });
        setBusy(false);
        router.refresh();
      }}
    >
      {status === "new" ? "처리함으로 표시" : "처리 전으로 되돌리기"}
    </button>
  );
}
