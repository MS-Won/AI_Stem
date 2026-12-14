// 축가(Ladida Wedding) 화면의 판단 로직. 요금제(대표 결정 12-15):
// Basic = 자르기·간주 빼기·페이드, Advanced = 키 조절·빠르기 ±10%·연습용 보컬 크기 선택. 편집 화면은 모두 같고 받을 때 쓴 기능으로 요금제가 정해진다.

export type Seg = [number, number];
export const FADE_IN = [0, 1, 2, 3] as const;
export const FADE_OUT = [0, 3, 5, 8] as const;
export const TEMPO = [-10, -5, 0, 5, 10] as const;
export const GUIDE_DB = [-6, -12, -20] as const;
export type WeddingSettings = {
  key: number;
  keep: Seg[];
  fadeIn: (typeof FADE_IN)[number];
  fadeOut: (typeof FADE_OUT)[number];
  guideDb: (typeof GUIDE_DB)[number];
  tempo: (typeof TEMPO)[number];
};
export type Plan = "basic" | "advanced";

const MIN_SEG = 1;

export function defaultSettings(duration: number): WeddingSettings {
  return { key: 0, keep: [[0, duration]], fadeIn: 0, fadeOut: 0, guideDb: -12, tempo: 0 };
}

export function planOf(s: WeddingSettings): Plan {
  return s.key !== 0 || s.tempo !== 0 || s.guideDb !== -12 ? "advanced" : "basic";
}

/** 앞(start)·끝(end) 손잡이: 그 바깥을 버린다. */
export function setTrim(keep: Seg[], start: number, end: number, duration: number): Seg[] {
  const a = Math.max(0, start);
  const b = Math.min(duration, end);
  return keep
    .map(([x, y]) => [Math.max(x, a), Math.min(y, b)] as Seg)
    .filter(([x, y]) => y - x >= MIN_SEG);
}

/** 구간 빼기(간주 등). */
export function cutRange(keep: Seg[], from: number, to: number): Seg[] {
  const [a, b] = from <= to ? [from, to] : [to, from];
  const out: Seg[] = [];
  for (const [x, y] of keep) {
    if (b <= x || a >= y) out.push([x, y]);
    else {
      if (a - x >= MIN_SEG) out.push([x, a]);
      if (y - b >= MIN_SEG) out.push([b, y]);
    }
  }
  return out;
}

export function totalLength(keep: Seg[]): number {
  return keep.reduce((t, [a, b]) => t + (b - a), 0);
}

const round = (x: number) => Math.round(x * 100) / 100;

export function toEdit(s: WeddingSettings, duration: number) {
  const keep = setTrim(s.keep, 0, duration, duration).map(([a, b]) => [round(a), round(b)] as Seg);
  return { keep, fade_in_s: s.fadeIn, fade_out_s: s.fadeOut, tempo_pct: s.tempo };
}

/** 저장된 설정(JSON)을 검사해 쓰고, 틀리면 기본값. */
export function settingsFrom(raw: unknown, duration: number): WeddingSettings {
  const d = defaultSettings(duration);
  if (!raw || typeof raw !== "object") return d;
  const r = raw as Record<string, unknown>;
  const key = r.key;
  const keep = r.keep;
  const okKeep =
    Array.isArray(keep) &&
    keep.length > 0 &&
    keep.every((g) => Array.isArray(g) && g.length === 2 && g.every((v) => typeof v === "number") && g[0] < g[1] && g[0] >= 0 && g[1] <= duration + 0.01);
  if (
    typeof key !== "number" || !Number.isInteger(key) || key < -6 || key > 6 ||
    !okKeep ||
    !(FADE_IN as readonly unknown[]).includes(r.fadeIn) ||
    !(FADE_OUT as readonly unknown[]).includes(r.fadeOut) ||
    !(GUIDE_DB as readonly unknown[]).includes(r.guideDb) ||
    !(TEMPO as readonly unknown[]).includes(r.tempo ?? 0)
  )
    return d;
  return { key, keep: keep as Seg[], fadeIn: r.fadeIn as WeddingSettings["fadeIn"], fadeOut: r.fadeOut as WeddingSettings["fadeOut"], guideDb: r.guideDb as WeddingSettings["guideDb"], tempo: (r.tempo ?? 0) as WeddingSettings["tempo"] };
}

export function fmtTime(sec: number): string {
  const s = Math.floor(Math.max(0, sec));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export const PLAN_LABEL: Record<Plan, string> = { basic: "Basic", advanced: "Advanced" };
