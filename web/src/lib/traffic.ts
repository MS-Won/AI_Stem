/**
 * 관리 화면 유입 그래프(2026-12-12, 대표 요청: 서치콘솔처럼 한눈에, 범례 = 유입 경로, 기간 선택).
 * 경로 묶음 규칙은 DB 함수 public._source_group과 같아야 한다.
 */
export type SourceKey = "google" | "youtube" | "naver" | "huggingface" | "reddit" | "producthunt" | "other" | "direct";
export type Metric = "visitors" | "views" | "new_users" | "jobs";
export type DailyRow = { day: string; source: string; visitors: number; views: number; new_users: number; jobs: number };

/** 색은 이 순서대로 고정(경로가 늘거나 줄어도 색이 바뀌지 않게). 어두운 화면용, 검증 통과(#151515 위). */
export const SOURCE_GROUPS: { key: SourceKey; label: string; color: string }[] = [
  { key: "google", label: "구글", color: "#338ced" },
  { key: "youtube", label: "유튜브", color: "#e76624" },
  { key: "naver", label: "네이버", color: "#00a888" },
  { key: "huggingface", label: "허깅페이스", color: "#d28e05" },
  { key: "reddit", label: "레딧", color: "#e24d8b" },
  { key: "producthunt", label: "프로덕트헌트", color: "#0aac23" },
  { key: "other", label: "그 밖", color: "#9887ef" },
  { key: "direct", label: "직접", color: "#eb6263" },
];

export const METRICS: { key: Metric; label: string }[] = [
  { key: "visitors", label: "방문자" },
  { key: "views", label: "페이지뷰" },
  { key: "new_users", label: "새 사용자" },
  { key: "jobs", label: "작업" },
];

export const RANGES = [
  { days: 7, label: "7일" },
  { days: 28, label: "28일" },
  { days: 90, label: "3개월" },
  { days: 365, label: "1년" },
];

const RULES: [SourceKey, RegExp][] = [
  ["youtube", /youtube|youtu\.be/],
  ["google", /google/],
  ["naver", /naver/],
  ["huggingface", /huggingface/],
  ["reddit", /reddit/],
  ["producthunt", /producthunt/],
];

function match(v: string): SourceKey {
  for (const [k, r] of RULES) if (r.test(v)) return k;
  return "other";
}

export function groupOf(utm: string | null, ref: string | null): SourceKey {
  if (utm) return match(utm);
  if (ref) return match(ref);
  return "direct";
}

function addDays(day: string, n: number): string {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

export function buildSeries(rows: DailyRow[], today: string, days: number, metric: Metric) {
  const dates = Array.from({ length: days }, (_, i) => addDays(today, i - days + 1));
  const idx = new Map(dates.map((d, i) => [d, i]));
  const totals: Record<Metric, number> = { visitors: 0, views: 0, new_users: 0, jobs: 0 };
  const by = new Map<string, number[]>();
  for (const r of rows) {
    const i = idx.get(r.day);
    if (i === undefined) continue;
    for (const m of METRICS) totals[m.key] += Number(r[m.key]) || 0;
    const v = Number(r[metric]) || 0;
    if (!by.has(r.source)) by.set(r.source, new Array(days).fill(0));
    by.get(r.source)![i] += v;
  }
  const series = SOURCE_GROUPS.filter((g) => by.get(g.key)?.some((v) => v > 0)).map((g) => ({ ...g, values: by.get(g.key)! }));
  return { dates, series, totals };
}
