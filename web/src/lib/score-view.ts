import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

/** Ladida Score 1차(12-23): Sound 작업이 끝날 때 워커가 만든 피아노 악보. 엔진 mrengine/score, 워커 process._upload_score. */
export type ScoreInfo = { tempo: number; key: string; notes: number; pages: number };
export type ScoreReport = { score?: ScoreInfo; score_skipped?: string };
export type ScoreState = "ready" | "noPiano" | "failed" | "none";

export function scoreState(paths: Record<string, string>, report: ScoreReport): ScoreState {
  if (paths.score_pdf) return "ready";
  const skipped = report.score_skipped;
  if (!skipped || skipped === "no_piano_stem") return "none";
  return skipped === "no_piano" ? "noPiano" : "failed";
}

export function scorePages(paths: Record<string, string>): string[] {
  const pages: string[] = [];
  for (let i = 1; paths[`score_page_${i}`]; i++) pages.push(paths[`score_page_${i}`]);
  return pages;
}

const DOWNLOADS = [
  ["score_pdf", "dlScorePdf", "pdf"],
  ["score_musicxml", "dlScoreXml", "musicxml"],
  ["score_midi", "dlScoreMidi", "mid"],
] as const;

export function scoreDownloads(paths: Record<string, string>, lang: Lang) {
  const t = dict(lang).result;
  return DOWNLOADS.filter(([key]) => paths[key]).map(([key, label], i) => ({ key, label: t[label], primary: i === 0 }));
}

export function scoreFileName(original: string, key: string, lang: Lang): string {
  const ext = DOWNLOADS.find(([k]) => k === key)?.[2] ?? "pdf";
  return `${original.replace(/\.[^.]+$/, "")} (${dict(lang).result.fileScore}).${ext}`;
}

/** music21 조성 이름("F major", "c# minor", "B- major") → "F장조" / "C♯ minor" */
export function keyLabel(key: string, lang: Lang): string {
  const m = /^([a-gA-G])([#-]*)\s+(major|minor)$/.exec(key.trim());
  if (!m) return key;
  const t = dict(lang).result;
  const acc = m[2].replaceAll("#", "♯").replaceAll("-", "♭");
  return `${m[1].toUpperCase()}${acc}${m[3] === "major" ? t.keyMajor : t.keyMinor}`;
}
