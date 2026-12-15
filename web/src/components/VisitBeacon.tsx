"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { FIRST_TOUCH_COOKIE, cookieValue, decodeFirstTouch } from "@/lib/first-touch";
import { INTERNAL_KEY, VISIT_DAY_KEY, internalWho, isBot, kstDay, visitArgs } from "@/lib/visit";

/** 페이지마다 방문 합계를 1 올린다(오늘 처음이면 방문자도 1). 실패해도 화면은 막지 않는다. */
export function VisitBeacon() {
  const pathname = usePathname();
  useEffect(() => {
    try {
      if (pathname.startsWith("/admin") || pathname.startsWith("/wedding/admin")) localStorage.setItem(INTERNAL_KEY, "1");
      if (isBot(navigator.userAgent, navigator.webdriver)) return;
      // 대표·개발 방문은 손님 숫자에 넣지 않고 따로 센다(12-16). 관리 화면 경로는 경로만 정리해 기록.
      const who = internalWho(location.hostname, !!localStorage.getItem(INTERNAL_KEY));
      if (who) {
        const path = pathname.replace(/^\/wedding\/make\/[0-9a-f-]{8,}/, "/wedding/make/id").slice(0, 100);
        createClient()
          .rpc("record_internal_visit", { p_path: path, p_who: who })
          .then(
            () => undefined,
            () => undefined,
          );
        return;
      }
      const today = kstDay(new Date());
      const touch = decodeFirstTouch(cookieValue(document.cookie, FIRST_TOUCH_COOKIE));
      const args = visitArgs(pathname, localStorage.getItem(VISIT_DAY_KEY), today, touch);
      if (!args) return;
      localStorage.setItem(VISIT_DAY_KEY, today);
      createClient()
        .rpc("record_visit", args)
        .then(
          () => undefined,
          () => undefined,
        );
    } catch {
      // localStorage 막힘 등: 집계는 부가 기능이라 무시
    }
  }, [pathname]);
  return null;
}
