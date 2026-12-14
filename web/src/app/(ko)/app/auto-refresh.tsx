"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** 대기·처리 중인 작업이 있을 때만 10초마다 화면을 새로 고친다. */
export function AutoRefresh({ active }: { active: boolean }) {
  const router = useRouter();
  useEffect(() => {
    if (!active) return;
    const t = setInterval(() => router.refresh(), 10_000);
    return () => clearInterval(t);
  }, [active, router]);
  return null;
}
