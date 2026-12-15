"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";

/** 요청사항 완료 체크(체크 = 처리함). */
export function RequestCheck({ id, done }: { id: number; done: boolean }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  return (
    <input
      type="checkbox"
      aria-label="처리 완료"
      className="h-5 w-5 cursor-pointer accent-[var(--color-accent,#e0457b)]"
      checked={done}
      disabled={busy}
      onChange={async () => {
        setBusy(true);
        await createClient().rpc("admin_set_pro_status", { p_id: id, p_status: done ? "new" : "done" });
        setBusy(false);
        router.refresh();
      }}
    />
  );
}
