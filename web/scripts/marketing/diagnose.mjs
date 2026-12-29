// 마케팅 매일 진단(설계 docs/superpowers/specs/2026-12-28-marketing-automation-design.md §5-A).
// 대표 PC 작업 스케줄러가 매일 07:00에 돌린다. 수치만 모으고 글은 쓰지 않는다(글쓰기는 클라우드 콘텐츠 세션).
//
// 실행: node --env-file=.env.local scripts/marketing/diagnose.mjs  (web/.env.local, 둘 다 선택)
//   NEXT_PUBLIC_SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY  — 없으면 방문자 구간을 건너뜀
//   GOOGLE_SEARCH_CONSOLE_KEY_FILE(JSON 키 파일 경로)    — 없으면 서치콘솔 구간을 건너뜀(설계 §0-4)
//
// 출력: docs/company/marketing/metrics/YYYY-MM-DD.json (전체 수치), daily.md에 한 줄 추가.
// 실패해도(네트워크 등) 할 수 있는 구간까지는 결과를 남긴다 — 한 구간의 오류가 전체를 막지 않는다.
import { writeFileSync, mkdirSync, existsSync, readFileSync, appendFileSync, readdirSync } from "node:fs";
import { createSign } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  bodyTextLength,
  canonicalHref,
  droppedFromIndex,
  hasNoindex,
  hreflangLangs,
  impressionsDropAlert,
  pageIssues,
  zeroVisitorStreak,
} from "./rules.mjs";

const SITE = "https://ladidalab.com";
// 서치콘솔 속성은 도메인 속성(ladidalab.com, http:// 없음, DNS 인증)이라 API의 site 식별자는
// URL이 아니라 sc-domain: 접두사를 쓴다(URL-접두사 속성이었으면 SITE + "/"를 그대로 썼을 것).
const GSC_SITE = "sc-domain:ladidalab.com";
const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "..", "..", "..");
const METRICS_DIR = path.join(REPO_ROOT, "docs", "company", "marketing", "metrics");
const DAILY_MD = path.join(REPO_ROOT, "docs", "company", "marketing", "daily.md");
// User-Agent는 ASCII만 허용된다(HTTP 헤더는 ByteString). Googlebot을 사칭하지 않고 우리 식별자를 그대로 쓴다.
const UA = "LadidaLabDiagnose/1.0 (+https://ladidalab.com; self-check, not impersonating Googlebot)";

function today() {
  // KST 기준 날짜(서버 시계가 UTC여도 대표 PC는 보통 로컬 시간대라 그대로 씀. 필요하면 나중에 TZ 보정).
  return new Date().toISOString().slice(0, 10);
}

async function fetchText(url, init) {
  try {
    const res = await fetch(url, { ...init, headers: { "user-agent": UA, ...(init?.headers ?? {}) } });
    return { status: res.status, text: await res.text().catch(() => "") };
  } catch (e) {
    return { status: 0, text: "", error: String(e) };
  }
}

async function checkSite() {
  const sm = await fetchText(`${SITE}/sitemap.xml`);
  if (!sm.text) return { error: "sitemap을 못 받음", pages: [], issues: [`sitemap.xml 요청 실패(${sm.status})`] };
  const urls = [...sm.text.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);
  const pages = [];
  for (const url of urls) {
    const { status, text } = await fetchText(url);
    pages.push({
      url,
      status,
      noindex: hasNoindex(text),
      canonical: canonicalHref(text),
      hreflang: hreflangLangs(text),
      bodyLen: bodyTextLength(text),
    });
  }
  const issues = pages.flatMap(pageIssues);
  return { pages, issues };
}

/** DB 방문자(설계 §5-A: 대표 PC에 이미 있는 읽기 전용 조회). 키 없으면 건너뜀. */
async function checkVisits() {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY;
  if (!url || !key) return { skipped: "SUPABASE_SERVICE_ROLE_KEY 없음" };
  const { createClient } = await import("@supabase/supabase-js");
  const admin = createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false } });
  const since = new Date(Date.now() - 14 * 86400_000).toISOString().slice(0, 10);
  const { data, error } = await admin.from("site_visits").select("day, visitors").gte("day", since);
  if (error) return { error: error.message };
  const byDay = new Map();
  for (const row of data ?? []) byDay.set(row.day, (byDay.get(row.day) ?? 0) + row.visitors);
  const days = [...byDay.keys()].sort();
  const dailyTotalsAsc = days.map((d) => byDay.get(d));
  return {
    last14: Object.fromEntries(days.map((d) => [d, byDay.get(d)])),
    zeroStreak: zeroVisitorStreak(dailyTotalsAsc),
  };
}

// ── 서치콘솔(선택, 키 있을 때만): JWT를 직접 만들어 토큰을 받는다(googleapis 의존성 추가 없이, indexnow.mjs와 같은 결로 가볍게) ──
function base64url(buf) {
  return Buffer.from(buf).toString("base64url");
}

function loadServiceAccount() {
  const file = process.env.GOOGLE_SEARCH_CONSOLE_KEY_FILE;
  if (!file || !existsSync(file)) return null;
  try {
    return JSON.parse(readFileSync(file, "utf-8"));
  } catch {
    return null;
  }
}

async function getAccessToken(sa, scope) {
  const now = Math.floor(Date.now() / 1000);
  const header = base64url(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claim = base64url(
    JSON.stringify({ iss: sa.client_email, scope, aud: "https://oauth2.googleapis.com/token", exp: now + 3600, iat: now }),
  );
  const signInput = `${header}.${claim}`;
  const signature = base64url(createSign("RSA-SHA256").update(signInput).sign(sa.private_key));
  const jwt = `${signInput}.${signature}`;
  const res = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: jwt }),
  });
  if (!res.ok) throw new Error(`토큰 발급 실패 ${res.status}: ${await res.text()}`);
  return (await res.json()).access_token;
}

async function searchAnalytics(token, startDate, endDate) {
  const res = await fetch(
    `https://searchconsole.googleapis.com/webmasters/v3/sites/${encodeURIComponent(GSC_SITE)}/searchAnalytics/query`,
    {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify({ startDate, endDate, dimensions: ["date"] }),
    },
  );
  if (!res.ok) throw new Error(`searchAnalytics 실패 ${res.status}: ${await res.text()}`);
  return res.json();
}

async function urlInspect(token, inspectionUrl) {
  const res = await fetch("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", {
    method: "POST",
    headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
    body: JSON.stringify({ inspectionUrl, siteUrl: GSC_SITE }),
  });
  if (!res.ok) throw new Error(`urlInspection 실패 ${res.status}: ${await res.text()}`);
  return res.json();
}

function dateNDaysAgo(n) {
  return new Date(Date.now() - n * 86400_000).toISOString().slice(0, 10);
}

async function checkSearchConsole(sitePages, prevMetrics) {
  const sa = loadServiceAccount();
  if (!sa) return { skipped: "GOOGLE_SEARCH_CONSOLE_KEY_FILE 없음(설계 §0-4 — 대표가 아직 안 만듦)" };
  try {
    const token = await getAccessToken(sa, "https://www.googleapis.com/auth/webmasters.readonly");
    const last7 = await searchAnalytics(token, dateNDaysAgo(7), dateNDaysAgo(1));
    const prev7 = await searchAnalytics(token, dateNDaysAgo(14), dateNDaysAgo(8));
    const sum = (r) => (r.rows ?? []).reduce((a, row) => a + (row.impressions ?? 0), 0);
    const last7Impr = sum(last7);
    const prev7Impr = sum(prev7);

    // URL 검사(쿼터 안에서, 사이트맵 전체): 색인 여부. 50개 안팎이라 하루 한도(2,000) 안에서 충분하다(설계 §3).
    const indexed = [];
    for (const p of sitePages) {
      try {
        const r = await urlInspect(token, p.url);
        if (r.inspectionResult?.indexStatusResult?.verdict === "PASS") indexed.push(p.url);
      } catch {
        // URL 검사 하나 실패해도 나머지는 계속 (한도·일시 오류 대비)
      }
    }
    const prevIndexed = prevMetrics?.searchConsole?.indexedUrls ?? indexed; // 어제 기록 없으면 비교하지 않음
    const dropped = droppedFromIndex(prevIndexed, indexed);

    return {
      last7Impressions: last7Impr,
      prev7Impressions: prev7Impr,
      impressionsDropAlert: impressionsDropAlert(last7Impr, prev7Impr),
      indexedUrls: indexed,
      droppedFromIndex: dropped,
    };
  } catch (e) {
    return { error: String(e?.message ?? e) };
  }
}

function loadPrevMetrics() {
  if (!existsSync(METRICS_DIR)) return null;
  const files = readdirSync(METRICS_DIR)
    .filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f))
    .sort();
  const last = files.at(-1);
  if (!last) return null;
  try {
    return JSON.parse(readFileSync(path.join(METRICS_DIR, last), "utf-8"));
  } catch {
    return null;
  }
}

async function main() {
  const date = today();
  const prev = loadPrevMetrics();
  const site = await checkSite();
  const visits = await checkVisits();
  const searchConsole = await checkSearchConsole(site.pages, prev);

  const alerts = [
    ...(site.issues ?? []),
    ...(visits.zeroStreak ? ["방문자 3일 연속 0"] : []),
    ...(searchConsole.impressionsDropAlert ? [`노출 7일 급감: ${searchConsole.prev7Impressions} → ${searchConsole.last7Impressions}`] : []),
    ...(searchConsole.droppedFromIndex?.length ? [`색인 빠짐: ${searchConsole.droppedFromIndex.join(", ")}`] : []),
  ];

  const result = { date, site: { pageCount: site.pages.length, issues: site.issues }, visits, searchConsole, alerts };

  mkdirSync(METRICS_DIR, { recursive: true });
  writeFileSync(path.join(METRICS_DIR, `${date}.json`), JSON.stringify(result, null, 2) + "\n", "utf-8");

  const skips = [
    visits.skipped ? `방문자 건너뜀(${visits.skipped})` : null,
    searchConsole.skipped ? `서치콘솔 건너뜀(${searchConsole.skipped})` : null,
  ].filter(Boolean);
  const line =
    `- ${date}: 사이트 ${site.pages.length}개 확인(오류 ${site.issues.length})` +
    (alerts.length ? ` — ⚠ ALERT: ${alerts.join(" / ")}` : " — 이상 없음") +
    (skips.length ? ` (${skips.join(", ")})` : "") +
    "\n";
  if (!existsSync(DAILY_MD)) {
    writeFileSync(DAILY_MD, "# 마케팅 매일 진단 기록\n\n한 줄씩 덧붙인다. 전체 수치는 metrics/YYYY-MM-DD.json.\n\n", "utf-8");
  }
  appendFileSync(DAILY_MD, line, "utf-8");

  console.log(line.trim());
  if (alerts.length) console.log("ALERT:", alerts);
}

main().catch((e) => {
  console.error("진단 실패:", e);
  process.exitCode = 1;
});
