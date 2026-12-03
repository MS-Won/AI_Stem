"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import type { Dict } from "@/lib/dict";

/** 대기·처리 중 작업 취소. 실수로 누르지 않게 한 번 더 묻는다(브라우저 확인 창 대신 화면 안에서). */
export function CancelButton({ jobId, t }: { jobId: string; t: Dict["jobs"] }) {
  const router = useRouter();
  const [state, setState] = useState<"idle" | "confirm" | "sending" | "error">("idle");

  async function cancel() {
    setState("sending");
    const { error } = await createClient().rpc("cancel_job", { p_job_id: jobId });
    if (error) setState("error");
    else router.refresh();
  }

  if (state === "idle")
    return (
      <button type="button" onClick={() => setState("confirm")} className="min-h-10 rounded-full border border-line px-4 text-sm text-text-sub hover:text-text">
        {t.cancel}
      </button>
    );
  if (state === "error") return <span role="alert" className="text-sm text-accent">{t.cancelFailed}</span>;
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <span className="text-text">{t.confirm}</span>
      <button
        type="button"
        onClick={() => void cancel()}
        disabled={state === "sending"}
        className="min-h-10 rounded-full bg-accent px-4 font-semibold text-on-accent disabled:opacity-60"
      >
        {state === "sending" ? t.canceling : t.yes}
      </button>
      <button
        type="button"
        onClick={() => setState("idle")}
        disabled={state === "sending"}
        className="min-h-10 rounded-full border border-line px-4 text-text"
      >
        {t.no}
      </button>
    </div>
  );
}
