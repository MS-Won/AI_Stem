// 마케팅 진단기의 순수 판단 로직(네트워크·DB 없음). diagnose.mjs와 테스트(src/lib/marketing-diagnose.test.ts)가 같이 쓴다.
// 설계: docs/superpowers/specs/2026-12-28-marketing-automation-design.md §5-A, §C.6

/** <head> 안의 robots/googlebot meta에 noindex가 있는지. */
export function hasNoindex(html) {
  const metas = [...html.matchAll(/<meta\s+[^>]*name=["'](robots|googlebot)["'][^>]*>/gi)];
  return metas.some((m) => /content=["'][^"']*noindex/i.test(m[0]));
}

/** canonical 주소(없으면 null). */
export function canonicalHref(html) {
  const m = html.match(/<link\s+[^>]*rel=["']canonical["'][^>]*href=["']([^"']+)["'][^>]*>/i);
  return m ? m[1] : null;
}

/** hreflang alternate가 가리키는 언어 목록. */
export function hreflangLangs(html) {
  return [...html.matchAll(/<link\s+[^>]*rel=["']alternate["'][^>]*hreflang=["']([^"']+)["'][^>]*>/gi)].map((m) => m[1]);
}

/** <body> 안의 보이는 글자 수(스크립트·스타일·태그 제거, 공백 정리). 아주 거친 근사치라 참고용. */
export function bodyTextLength(html) {
  const body = html.match(/<body[^>]*>([\s\S]*)<\/body>/i)?.[1] ?? html;
  const text = body
    .replace(/<script[\s\S]*?<\/script>/gi, " ")
    .replace(/<style[\s\S]*?<\/style>/gi, " ")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  return text.length;
}

/**
 * 사이트맵 주소 하나를 받아서 본 결과(응답 코드·noindex·canonical·hreflang 수·본문 길이)를 이상 신호 목록으로.
 * 비정상 응답(200이 아님)과 의도하지 않은 noindex만 "이상"으로 본다(설계 §5-A 3번째 규칙).
 * 본문 길이는 JSON에만 남기고 여기서 경보를 울리지 않는다 — 짧다고 바로 틀린 건 아니라 사람이 본다.
 */
export function pageIssues(page) {
  const issues = [];
  if (page.status !== 200) issues.push(`${page.url}: 응답 ${page.status}`);
  if (page.status === 200 && page.noindex) issues.push(`${page.url}: 의도하지 않은 noindex`);
  return issues;
}

/** 최근 7일 노출 합이 그 직전 7일보다 50% 이상 줄었으면 경보(설계 §5-A 1번째 규칙). prev가 0이면 비교 의미가 없어 건너뛴다. */
export function impressionsDropAlert(last7, prev7) {
  if (prev7 <= 0) return false;
  return last7 <= prev7 * 0.5;
}

/** 어제는 색인돼 있었는데 오늘 빠진 주소 목록(설계 §5-A 2번째 규칙). */
export function droppedFromIndex(prevIndexedUrls, currIndexedUrls) {
  const curr = new Set(currIndexedUrls);
  return prevIndexedUrls.filter((u) => !curr.has(u));
}

/**
 * 최근 날짜 오름차순 방문자 합 배열에서 "끝에서 3일 연속 0"인지(설계 §5-A 4번째 규칙).
 * 데이터가 3일 미만이면 판단하지 않는다(아직 신호가 아님 — 오탐 방지).
 */
export function zeroVisitorStreak(dailyTotalsAsc) {
  if (dailyTotalsAsc.length < 3) return false;
  const last3 = dailyTotalsAsc.slice(-3);
  return last3.every((v) => v === 0);
}

/** YYYY-MM-DD → ISO 주차 키(YYYY-Www, 월요일 시작, 1월 4일이 항상 1주차). 주 상한(설계 §C.6)을 셀 때 쓴다. */
export function isoWeekKey(dateStr) {
  const d = new Date(`${dateStr}T00:00:00Z`);
  const dayNr = (d.getUTCDay() + 6) % 7; // 월=0 ... 일=6
  d.setUTCDate(d.getUTCDate() - dayNr + 3); // 그 주의 목요일로 옮긴다(연말·연초 걸침 보정)
  const isoYear = d.getUTCFullYear();
  const jan4 = new Date(Date.UTC(isoYear, 0, 4)); // 1월 4일은 언제나 1주차
  const jan4DayNr = (jan4.getUTCDay() + 6) % 7;
  const week1Thursday = new Date(jan4);
  week1Thursday.setUTCDate(jan4.getUTCDate() - jan4DayNr + 3);
  const week = 1 + Math.round((d - week1Thursday) / (7 * 24 * 3600 * 1000));
  return `${isoYear}-W${String(week).padStart(2, "0")}`;
}

/** 날짜 목록을 ISO 주 단위로 묶어 개수를 센다. cap을 넘는 주만 돌려준다(상한 위반 찾기). */
export function weeksOverCap(dateStrs, cap) {
  const counts = new Map();
  for (const d of dateStrs) counts.set(isoWeekKey(d), (counts.get(isoWeekKey(d)) ?? 0) + 1);
  return [...counts.entries()].filter(([, n]) => n > cap);
}

/** 두 글의 유사도(Jaccard, 2글자 이상 토큰 기준). 0~1, 1에 가까울수록 같은 내용. 품질 관문 1번(설계 §C.1). */
export function textSimilarity(a, b) {
  const tokens = (s) =>
    new Set(
      s
        .toLowerCase()
        .replace(/[^\p{L}\p{N}\s]/gu, " ")
        .split(/\s+/)
        .filter((t) => t.length >= 2),
    );
  const ta = tokens(a);
  const tb = tokens(b);
  if (ta.size === 0 || tb.size === 0) return 0;
  let inter = 0;
  for (const t of ta) if (tb.has(t)) inter++;
  const union = ta.size + tb.size - inter;
  return union === 0 ? 0 : inter / union;
}
