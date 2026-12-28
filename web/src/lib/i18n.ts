// 언어(한국어/영어) 판단. 대표 결정 2026-12-03: 지금은 ko·en 두 개, 나중에 늘린다.
// 공개 페이지는 한국어가 지금 주소, 영어는 /en 아래. 작업 화면(/app, /login)은 주소 없이 쿠키 언어로 보인다.

export const LANGS = ["ko", "en"] as const;
export type Lang = (typeof LANGS)[number];
export const LANG_COOKIE = "lang";

/** 영어 주소(/en/...)가 따로 있는 공개 페이지. */
export const LOCALIZED_PATHS = ["/", "/voice-cut", "/stem", "/score", "/balance", "/mr-key", "/drum-mr", "/wedding-mr", "/bass-extract", "/mr-meaning", "/hymn-mr", "/terms", "/privacy", "/copyright"] as const;

export function isLang(v: unknown): v is Lang {
  return typeof v === "string" && (LANGS as readonly string[]).includes(v);
}

export type LangHints = { cookie?: string | null; country?: string | null; acceptLanguage?: string | null };

/** 직접 고른 언어(쿠키) → 접속 국가(한국=한국어, 그 밖=영어) → 브라우저 언어 → 한국어. */
export function pickLang(h: LangHints): Lang {
  if (isLang(h.cookie)) return h.cookie;
  if (h.country) return h.country.toUpperCase() === "KR" ? "ko" : "en";
  if (h.acceptLanguage) return h.acceptLanguage.trim().toLowerCase().startsWith("ko") ? "ko" : "en";
  return "ko";
}

/** 가이드 글(/guides, /guides/<slug>)은 모두 두 언어로 쓴다(guide-list 테스트가 확인). */
function isLocalized(base: string): boolean {
  return (LOCALIZED_PATHS as readonly string[]).includes(base) || base === "/guides" || base.startsWith("/guides/");
}

function basePath(path: string): string {
  if (path === "/en") return "/";
  if (path.startsWith("/en/")) return path.slice(3);
  return path;
}

/** 공개 페이지의 언어: /en... 이면 en, 영어 주소가 있는 한국어 페이지면 ko, 그 밖(작업 화면)은 null. */
export function langOfPath(path: string): Lang | null {
  if (path === "/en" || path.startsWith("/en/")) return "en";
  return isLocalized(path) ? "ko" : null;
}

/** 같은 페이지의 다른 언어 주소. 영어 주소가 없는 화면은 주소를 그대로 둔다. */
export function localePath(path: string, lang: Lang): string {
  const base = basePath(path);
  if (!isLocalized(base)) return path;
  if (lang === "ko") return base;
  return base === "/" ? "/en" : `/en${base}`;
}

/** 직접 고른 언어(쿠키)가 이 페이지 언어와 다를 때만 옮길 곳. 옮길 필요가 없으면 null.
 * 12-28: 접속 국가·브라우저 언어로 추측해 자동으로 옮기지 않는다(구글 권고, 구글 노출 급락 점검). 대신 suggestLang 안내 띠. */
export function redirectTarget(path: string, h: LangHints): string | null {
  const current = langOfPath(path);
  if (!current || !isLang(h.cookie)) return null;
  return h.cookie === current ? null : localePath(path, h.cookie);
}

/** 안내 띠로 권할 언어: 고른 언어(쿠키)가 없고, 브라우저 첫 언어가 이 공개 페이지 언어와 다를 때. 아니면 null. */
export function suggestLang(path: string, browserLangs: readonly string[], cookie: string | null | undefined): Lang | null {
  const current = langOfPath(path);
  if (!current || isLang(cookie) || browserLangs.length === 0) return null;
  const want: Lang = browserLangs[0].trim().toLowerCase().startsWith("ko") ? "ko" : "en";
  return want === current ? null : want;
}

const BOT = /bot|crawl|spider|slurp|yeti|daum|bingpreview|facebookexternalhit|embedly|lighthouse|google-inspectiontool|googleother/i;
export function isBot(userAgent: string | null): boolean {
  return !!userAgent && BOT.test(userAgent);
}
