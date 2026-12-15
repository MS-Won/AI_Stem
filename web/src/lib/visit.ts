/**
 * 방문자 집계(2026-12-11, 대표 요청 "admin에 총 방문자 수").
 * 브라우저 localStorage에 '마지막 방문 날짜'만 남기고, 서버에는 (날짜, 경로, 방문자 수, 페이지뷰 수) 합계만 쌓는다.
 * 사람을 구분하는 ID·IP·쿠키는 저장하지 않는다. 같은 브라우저는 하루 1명으로 센다(누적 = 하루 단위 합).
 */
export const VISIT_DAY_KEY = "ll_visit_day";
/** 관리 화면을 연 브라우저(대표)는 이 표시가 남아 이후 방문을 세지 않는다. */
export const INTERNAL_KEY = "ll_internal";

export type VisitStats = { today: number; d7: number; total: number; views_total: number };

export function kstDay(d: Date): string {
  return new Date(d.getTime() + 9 * 3600 * 1000).toISOString().slice(0, 10);
}

const BOT = /bot|crawl|spider|slurp|yeti|daum|bingpreview|headless|lighthouse|pagespeed|facebookexternalhit|preview/i;

export function isBot(ua: string, webdriver: boolean): boolean {
  return webdriver || BOT.test(ua);
}

/** 보낼 RPC 인자. 관리 화면이면 null(세지 않음). */
export function visitArgs(
  pathname: string,
  storedDay: string | null,
  today: string,
  touch: { source: string | null; ref: string | null } | null = null,
): { p_path: string; p_new: boolean; p_src: string | null; p_ref: string | null } | null {
  const path = (pathname.split(/[?#]/)[0].replace(/[^A-Za-z0-9/_.-]/g, "").slice(0, 100) || "/").replace(/^\/wedding\/make\/[0-9a-f-]{8,}/, "/wedding/make/id");
  if (path === "/admin" || path.startsWith("/admin/") || path.startsWith("/wedding/admin")) return null;
  // 유입 경로 = 첫 방문 쿠키(ll_src, 30일). 없으면 직접.
  return { p_path: path, p_new: storedDay !== today, p_src: touch?.source ?? null, p_ref: touch?.ref ?? null };
}

export function visitorLine(s: VisitStats | null): string {
  if (!s) return "방문자: 확인 못 함";
  return `방문자 오늘 ${s.today}명 · 최근 7일 ${s.d7}명 · 누적 ${s.total}명 (페이지뷰 누적 ${s.views_total})`;
}

/** 내부 방문 구분: localhost = 개발(기획실 테스트), 관리 화면을 연 브라우저 = 대표. 손님이면 null. */
export function internalWho(hostname: string, adminFlag: boolean): "dev" | "admin" | null {
  if (hostname === "localhost" || hostname === "127.0.0.1" || hostname === "[::1]") return "dev";
  return adminFlag ? "admin" : null;
}
