import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

/** Ladida Score: 워커가 만든 피아노 악보(12-23)·드럼 악보(12-27). 엔진 mrengine/score, 워커 process._upload_score.
 *  키: 피아노 score_pdf·score_page_1 …(12-23 그대로), 드럼 score_drums_pdf·score_drums_page_1 … */
export type ScoreKind = "piano" | "drums";
export type ScoreInfo = { tempo: number; key?: string; notes?: number; hits?: number; pages: number };
export type ScoreReport = { score?: ScoreInfo; score_skipped?: string; score_drums?: ScoreInfo; score_drums_skipped?: string };
export type ScoreState = "ready" | "absent" | "failed" | "none";

const KEY: Record<ScoreKind, string> = { piano: "score_", drums: "score_drums_" };

export function scoreState(paths: Record<string, string>, report: ScoreReport, kind: ScoreKind = "piano"): ScoreState {
  if (paths[`${KEY[kind]}pdf`]) return "ready";
  const skipped = kind === "piano" ? report.score_skipped : report.score_drums_skipped;
  if (!skipped || skipped.endsWith("_stem")) return "none";
  return skipped === "no_piano" || skipped === "no_drums" ? "absent" : "failed";
}

export function scorePages(paths: Record<string, string>, kind: ScoreKind = "piano"): string[] {
  const pages: string[] = [];
  for (let i = 1; paths[`${KEY[kind]}page_${i}`]; i++) pages.push(paths[`${KEY[kind]}page_${i}`]);
  return pages;
}

const DOWNLOADS = [
  ["pdf", "dlScorePdf", "pdf"],
  ["musicxml", "dlScoreXml", "musicxml"],
  ["midi", "dlScoreMidi", "mid"],
] as const;

export function scoreDownloads(paths: Record<string, string>, lang: Lang, kind: ScoreKind = "piano") {
  const t = dict(lang).result;
  return DOWNLOADS.filter(([k]) => paths[KEY[kind] + k]).map(([k, label], i) => ({ key: KEY[kind] + k, label: t[label], primary: i === 0 }));
}

export function scoreFileName(original: string, key: string, lang: Lang): string {
  const t = dict(lang).result;
  const drums = key.startsWith(KEY.drums);
  const ext = DOWNLOADS.find(([k]) => key === (drums ? KEY.drums : KEY.piano) + k)?.[2] ?? "pdf";
  return `${original.replace(/\.[^.]+$/, "")} (${drums ? t.fileDrumScore : t.fileScore}).${ext}`;
}

/** music21 조성 이름("F major", "c# minor", "B- major") → "F장조" / "C♯ minor" */
export function keyLabel(key: string, lang: Lang): string {
  const m = /^([a-gA-G])([#-]*)\s+(major|minor)$/.exec(key.trim());
  if (!m) return key;
  const t = dict(lang).result;
  const acc = m[2].replaceAll("#", "♯").replaceAll("-", "♭");
  return `${m[1].toUpperCase()}${acc}${m[3] === "major" ? t.keyMajor : t.keyMinor}`;
}
