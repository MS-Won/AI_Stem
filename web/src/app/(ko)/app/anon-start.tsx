"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { saveFirstTouch } from "@/lib/first-touch-client";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

/** Beta: 로그인 없이 쓰도록 이 브라우저용 익명 사용자를 만든다. */
export function AnonStart({ lang }: { lang: Lang }) {
  const t = dict(lang).app;
  const router = useRouter();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    void (async () => {
      const supabase = createClient();
      const { error } = await supabase.auth.signInAnonymously();
      if (error) return setFailed(true);
      await saveFirstTouch(supabase);
      router.refresh();
    })();
  }, [router]);
  return (
    <p className="p-8 text-text-sub">
      {failed ? t.startFailed : t.starting}
    </p>
  );
}
