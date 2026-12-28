/** 검색 노출(SEO) 기본값. 도메인을 사면 Vercel 환경변수 NEXT_PUBLIC_SITE_URL만 바꾼다. */
export function siteUrl(env: Record<string, string | undefined> = process.env): string {
  return (env.NEXT_PUBLIC_SITE_URL || "https://ladidalab.com").replace(/\/+$/, "");
}

export const SITE_NAME = "Ladida Lab";

/** 메인: 보컬제거·음원 분리(넓은 검색어). 서브: 합창·뮤지컬 MR(좁은 검색어). 대표 결정 2026-12-03 */
export const SITE_KEYWORDS = [
  "보컬제거",
  "보컬 제거",
  "MR 만들기",
  "음원 분리",
  "AI 보컬 리무버",
  "반주 추출",
  "Stem 분리",
  "vocal remover",
  "AI voice removal",
  "합창 MR",
  "뮤지컬 MR",
  "찬양 MR",
  "Ladida Lab",
  "라디다랩",
];

export const SITE_TITLE = "보컬제거 · AI 음원 분리 — 반주까지 복구하는 고퀄리티 Stem | Ladida Lab";
export const SITE_DESCRIPTION =
  "AI 보컬제거로 MR 만들기. 보컬과 함께 비어 버린 반주를 원곡에서 복구해 고퀄리티 Stem을 만듭니다. 그래서 합창곡도 꽉 찬 MR로. 지금은 Beta — 로그인 없이 무료.";

/** sitemap에 싣는 공개 페이지(개인 작업 화면 /app/..., 관리 화면은 뺀다). */
/** 12-28 검색 제외(얇은 페이지): 준비 중 /balance, 본문이 짧은 도구 소개 /stem·/voice-cut(홈과 같은 검색어). 링크는 그대로 따라가게 둔다. */
export const NOINDEX_PATHS = ["/voice-cut", "/stem", "/balance"];

export const PUBLIC_PATHS = ["/", "/voice-cut", "/stem", "/score", "/balance", "/mr-key", "/drum-mr", "/wedding-mr", "/bass-extract", "/mr-meaning", "/hymn-mr", "/terms", "/privacy", "/copyright"];

/** 네이버 서치어드바이저 소유 확인(HTML 태그 방식, 2026-12-03). 지우면 확인이 풀린다. */
export const NAVER_SITE_VERIFICATION = "93214f8700a510bf0630deb7abf876e43b1d1326";
