/**
 * 첫 방문 유입 경로(대표 결정 2026-12-06, 구현 12-08).
 * 공개 페이지 첫 접속 때 utm_*와 referrer 도메인을 쿠키(30일)에 남기고, 익명 사용자를 만들거나 작업을 만들 때
 * record_first_touch RPC로 그 사용자에 한 번만 붙인다. IP·전체 referrer 주소·검색어는 저장하지 않는다.
 * UTM 규칙: docs/company/marketing/2026-12-03-keywords-communities.md (소문자·밑줄).
 */
export const FIRST_TOUCH_COOKIE = "ll_src";
export const FIRST_TOUCH_MAX_AGE = 60 * 60 * 24 * 30;

export type FirstTouch = {
  source: string | null;
  medium: string | null;
  campaign: string | null;
  content: string | null;
  term: string | null;
  ref: string | null;
  landing: string;
};

const UTM = ["source", "medium", "campaign", "content", "term"] as const;
/** 로그인 왕복(구글 계정·Supabase 인증)에서 돌아올 때의 referrer는 유입 경로가 아니다. */
const IGNORED_REF = [/^accounts\.google\./, /\.supabase\.co$/];

function token(v: unknown): string | null {
  if (typeof v !== "string") return null;
  const t = v.trim().toLowerCase().replace(/[^a-z0-9_.-]/g, "").slice(0, 64);
  return t || null;
}

function bareHost(h: string): string {
  return h.toLowerCase().replace(/^www\./, "");
}

function refDomain(v: unknown): string | null {
  if (typeof v !== "string" || !v) return null;
  let host: string;
  try {
    host = new URL(v.includes("://") ? v : `https://${v}`).hostname;
  } catch {
    return null;
  }
  return token(bareHost(host));
}

function landingPath(v: unknown): string {
  if (typeof v !== "string") return "/";
  const p = v.split(/[?#]/)[0].replace(/[^A-Za-z0-9/_.-]/g, "").slice(0, 100);
  return p.startsWith("/") ? p : "/";
}

/** 요청 주소와 Referer 헤더에서 첫 방문 정보를 만든다. utm도 바깥 referrer도 없으면 null(직접). */
export function firstTouchFrom(url: URL, referer: string | null, ownHost: string): FirstTouch | null {
  const utm = Object.fromEntries(UTM.map((k) => [k, token(url.searchParams.get(`utm_${k}`))])) as Record<
    (typeof UTM)[number],
    string | null
  >;
  let ref = refDomain(referer);
  if (ref && (ref === bareHost(ownHost) || IGNORED_REF.some((r) => r.test(ref!)))) ref = null;
  if (!utm.source && !utm.medium && !utm.campaign && !ref) return null;
  return { ...utm, ref, landing: landingPath(url.pathname) };
}

/** 쿠키 값(날 JSON). Next.js cookies.set이 알아서 URL 인코딩한다(여기서 또 하면 이중 인코딩). */
export function encodeFirstTouch(t: FirstTouch): string {
  return JSON.stringify(t);
}

/** 쿠키는 브라우저가 고칠 수 있으므로 읽을 때 다시 거른다(DB 함수도 한 번 더 거른다). */
export function decodeFirstTouch(raw: string | undefined | null): FirstTouch | null {
  if (!raw) return null;
  let o: Record<string, unknown> | null = null;
  let v = raw;
  // 인코딩이 한 번이든 두 번이든 읽는다(예전 이중 인코딩 쿠키 포함)
  for (let i = 0; i < 3 && o === null; i++) {
    try {
      o = JSON.parse(v);
    } catch {
      try {
        const d = decodeURIComponent(v);
        if (d === v) return null;
        v = d;
      } catch {
        return null;
      }
    }
  }
  if (!o || typeof o !== "object") return null;
  const t: FirstTouch = {
    source: token(o.source),
    medium: token(o.medium),
    campaign: token(o.campaign),
    content: token(o.content),
    term: token(o.term),
    ref: refDomain(o.ref),
    landing: landingPath(o.landing),
  };
  return t.source || t.medium || t.campaign || t.ref ? t : null;
}

export function firstTouchRpcArgs(t: FirstTouch) {
  return {
    p_source: t.source,
    p_medium: t.medium,
    p_campaign: t.campaign,
    p_content: t.content,
    p_term: t.term,
    p_ref: t.ref,
    p_landing: t.landing,
  };
}

/** admin_sources가 돌려주는 경로 키: utm_source, 없으면 'ref:도메인', 둘 다 없으면 'direct'. */
export function sourceLabel(key: string): string {
  if (key === "direct") return "직접";
  if (key.startsWith("ref:")) return `${key.slice(4)} (referrer)`;
  return key;
}

/** "a=1; b=2" 형태(document.cookie)에서 이름이 정확히 같은 값 하나. */
export function cookieValue(cookies: string, name: string): string | undefined {
  for (const part of cookies.split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return undefined;
}

export type ExternalStats = { users_7d: number; jobs_7d: number; keys_7d: number };

/** /admin 맨 위 한 줄. 외부 사용자 = 최근 7일에 작업을 만든 사람(관리자·@example.com 테스트 계정 제외). */
export function externalLine(s: ExternalStats | null): string {
  if (!s) return "외부 사용자: 확인 못 함";
  return `최근 7일 외부 사용자 ${s.users_7d}명 (대표·테스트 계정 제외) · 외부 작업 ${s.jobs_7d}건 · 키 변환 ${s.keys_7d}건`;
}
