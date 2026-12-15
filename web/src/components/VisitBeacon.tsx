"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { createClient } from "@/lib/supabase/client";
import { FIRST_TOUCH_COOKIE, cookieValue, decodeFirstTouch } from "@/lib/first-touch";
import { INTERNAL_KEY, VISIT_DAY_KEY, isBot, kstDay, visitArgs } from "@/lib/visit";

/** 페이지마다 방문 합계를 1 올린다(오늘 처음이면 방문자도 1). 실패해도 화면은 막지 않는다. */
export function VisitBeacon() {
  const pathname = usePathname();
  useEffect(() => {
    try {
      if (pathname.startsWith("/admin") || pathname.startsWith("/wedding/admin")) localStorage.setItem(INTERNAL_KEY, "1");
      if (localStorage.getItem(INTERNAL_KEY) || isBot(navigator.userAgent, navigator.webdriver)) return;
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
