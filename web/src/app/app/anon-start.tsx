"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";

/** Beta: 로그인 없이 쓰도록 이 브라우저용 익명 사용자를 만든다. */
export function AnonStart() {
  const router = useRouter();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    void (async () => {
      const { error } = await createClient().auth.signInAnonymously();
      if (error) setFailed(true);
      else router.refresh();
    })();
  }, [router]);
  return (
    <p className="p-8 text-text-sub">
      {failed ? "시작하지 못했습니다. 새로고침해 주세요." : "준비하는 중…"}
    </p>
  );
}
