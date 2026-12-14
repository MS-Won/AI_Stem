"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { authLinkKind } from "@/lib/auth-link";
import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { createClient } from "@/lib/supabase/client";
import { SignOutButton } from "@/app/(ko)/app/sign-out-button";

/** 모든 화면 오른쪽 위의 계정 링크. 공개 페이지는 미리 렌더링되므로 로그인 상태는 브라우저에서 읽는다.
 *  구글 로그인이면 '내 작업'과 '로그아웃'(대표 요청 2026-12-09). Beta 익명 계정은 로그아웃하면 작업 목록을 잃으므로 '로그인'만. */
export function AuthLink({ lang }: { lang: Lang }) {
  const [kind, setKind] = useState<"login" | "app">("login");
  useEffect(() => {
    let alive = true;
    createClient()
      .auth.getSession()
      .then(({ data }) => {
        if (alive) setKind(authLinkKind(data.session?.user ?? null));
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, []);
  const t = dict(lang).app;
  return kind === "login" ? (
    <Link href="/login?next=/app" className="text-sm font-semibold text-text no-underline hover:text-accent">
      {t.login}
    </Link>
  ) : (
    <span className="flex items-center gap-4">
      <Link href="/app" className="text-sm font-semibold text-text no-underline hover:text-accent">
        {t.myJobs}
      </Link>
      <SignOutButton label={t.logout} />
    </span>
  );
}
