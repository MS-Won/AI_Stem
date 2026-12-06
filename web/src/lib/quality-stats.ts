/** 품질 분석 1단계 관리 화면(/admin/quality) 집계. 분석 행은 사용자·작업과 끊겨 있다(대표 결정 2026-12-04). */

export type AnalysisRow = {
  created_on: string;
  schema_version: number;
  file_info: Record<string, unknown>;
  quality: Record<string, unknown>;
};

export type Group = {
  input: string;
  choir: string;
  count: number;
  errors: number;
  hollow: number | null; // 보컬 구간 MR 꺼짐(dB, 중앙값의 평균)
  leftover: number | null; // 남은 보컬 비율 평균
  a1: number | null; // A1 위반 비율 평균
  lufs: number | null; // 입력 음량 평균
};

/** 표본이 이보다 적으면 결론을 보류한다(설계서 6항). */
export const MIN_SAMPLE = 30;

const LOSSLESS = new Set(["flac", "alac", "wavpack", "ape"]);

const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** 입력 품질: 무손실 / 손실 압축은 고음역 차단 주파수로 고음질·보통·저음질(128k·영상 추출 흔적). */
export function inputClass(fi: Record<string, unknown>): string {
  const codec = typeof fi.codec === "string" ? fi.codec : "";
  if (codec.startsWith("pcm_") || LOSSLESS.has(codec)) return "무손실";
  const cut = num(fi.cutoff_hz);
  if (!codec || cut === null) return "알 수 없음";
  if (cut >= 19500) return "손실·고음질";
  if (cut >= 16500) return "손실·보통";
  return "손실·저음질";
}

export function choirClass(q: Record<string, unknown>): string {
  return (num(q.choir_ratio) ?? 0) > 0.05 ? "합창 있음" : "합창 없음";
}

function mean(xs: (number | null)[]): number | null {
  const v = xs.filter((x): x is number => x !== null);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
}

export function aggregate(rows: AnalysisRow[]): Group[] {
  const by = new Map<string, AnalysisRow[]>();
  for (const r of rows) {
    const key = `${inputClass(r.file_info)}|${choirClass(r.quality)}`;
    by.set(key, [...(by.get(key) ?? []), r]);
  }
  return [...by.entries()]
    .map(([key, rs]) => {
      const [input, choir] = key.split("|");
      return {
        input,
        choir,
        count: rs.length,
        errors: rs.filter((r) => "error" in r.quality).length,
        hollow: mean(rs.map((r) => num(r.quality.hollow_drop_db_median))),
        leftover: mean(rs.map((r) => num(r.quality.leftover_vocal_ratio))),
        a1: mean(rs.map((r) => num(r.quality.a1_violation_ratio))),
        lufs: mean(rs.map((r) => num(r.file_info.lufs))),
      };
    })
    .sort((a, b) => b.count - a.count);
}

/** 가장 나쁜 조합: 보컬 구간 꺼짐(대표 피드백 1번 '갑자기 작아지고 먹먹해짐')이 큰 순. */
export function worst(groups: Group[], n = 5): Group[] {
  return groups
    .filter((g) => g.hollow !== null)
    .sort((a, b) => (b.hollow ?? 0) - (a.hollow ?? 0))
    .slice(0, n);
}

/** ?days= 값: 7, 30, all(null). 그 밖은 30. */
export function parseDays(v: string | undefined): number | null {
  if (v === "all") return null;
  if (v === "7") return 7;
  return 30;
}
