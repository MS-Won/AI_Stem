import type { SupabaseClient } from "@supabase/supabase-js";
import { FIRST_TOUCH_COOKIE, cookieValue, decodeFirstTouch, firstTouchRpcArgs } from "@/lib/first-touch";

/** 쿠키에 남은 첫 방문 경로를 지금 사용자에 붙인다(DB가 사용자당 한 번만 받음). 실패해도 화면 흐름은 막지 않는다. */
export async function saveFirstTouch(supabase: SupabaseClient): Promise<void> {
  const t = decodeFirstTouch(cookieValue(document.cookie, FIRST_TOUCH_COOKIE));
  if (!t) return;
  try {
    await supabase.rpc("record_first_touch", firstTouchRpcArgs(t));
  } catch {
    // 유입 기록은 부가 기능이라 무시
  }
}
