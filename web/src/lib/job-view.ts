import { dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";

// 작업·결과 화면의 판단 로직. 화면 컴포넌트는 이 함수들의 결과를 그리기만 한다.

export type JobStatus = "queued" | "processing" | "done" | "failed" | "canceled";

/** 대기·처리 중인 작업만 사용자가 취소할 수 있다(cancel_job RPC와 같은 규칙). */
export function canCancel(status: JobStatus): boolean {
  return status === "queued" || status === "processing";
}

/** 고른 파일 크기: MB 소수 한 자리. */
export function formatSize(bytes: number): string {
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

export type Report = {
  duration_s: number;
  sections: { start_s: number; end_s: number; kind: "choir" | "lead" }[];
  residual_spans: { start_s: number; end_s: number }[];
  timings_s: Record<string, number>;
  lossless_omitted?: boolean;
};

/** 워커는 곡을 처리하는 동안(최대 십여 분) 생존 신호를 보내지 않으므로 넉넉히 잡는다. */
export const WORKER_ASLEEP_MS = 15 * 60_000;
/** 곡 길이를 모를 때의 예상 처리 시간 (RTX 3060 실측 7~8분 + 악기 분리 + 여유). */
export const DEFAULT_PROCESS_S = 10 * 60;

export function isWorkerAsleep(lastSeenIso: string | null, now: Date): boolean {
  if (!lastSeenIso) return true;
  return now.getTime() - new Date(lastSeenIso).getTime() > WORKER_ASLEEP_MS;
}

/** 0 대기, 1 보컬 분리, 2 합창 구간 복구, 3 남은 보컬 점검, 4 완료 */
export type Step = 0 | 1 | 2 | 3 | 4;
/** remainingMin은 queued일 때만 쓰는 '보통 이 정도' 추정치. processing은 elapsedMin(실제 경과)을 보여 준다 —
 * 남은 시간은 곡 길이를 모르면 추측이라 '9분 남음'처럼 틀린 숫자로 신뢰를 깎는다(대표 2026-12-27). */
export type Progress = { fraction: number; step: Step; remainingMin: number; elapsedMin: number };

export function estimateProgress(
  status: JobStatus,
  startedAtIso: string | null,
  now: Date,
  expectedS: number = DEFAULT_PROCESS_S,
): Progress {
  if (status === "done") return { fraction: 1, step: 4, remainingMin: 0, elapsedMin: 0 };
  if (status === "failed" || status === "canceled") return { fraction: 0, step: 0, remainingMin: 0, elapsedMin: 0 };
  if (status === "queued" || !startedAtIso)
    return { fraction: 0, step: 0, remainingMin: Math.ceil(expectedS / 60), elapsedMin: 0 };
  const elapsed = (now.getTime() - new Date(startedAtIso).getTime()) / 1000;
  const fraction = Math.min(Math.max(elapsed / expectedS, 0), 0.95);
  // 실측 비중: 분리 약 55%, 복구·음량 약 3%, 잔여 보컬 점검 약 42%
  const step: Step = fraction < 0.5 ? 1 : fraction < 0.6 ? 2 : 3;
  const remainingMin = Math.max(1, Math.ceil((expectedS - elapsed) / 60));
  const elapsedMin = Math.max(0, Math.round(elapsed / 60));
  return { fraction, step, remainingMin, elapsedMin };
}

export type Download = { key: string; label: string; primary: boolean };

const DOWNLOAD_ORDER = [
  ["mr_restored_wav", "dlRestoredWav"],
  ["mr_restored_flac", "dlRestoredFlac"],
  ["mr_restored_mp3", "dlRestoredMp3"],
  ["mr_baseline_mp3", "dlBaselineMp3"],
  ["vocals_mp3", "dlVocalsMp3"],
  ["drums_mp3", "dlDrumsMp3"],
  ["bass_mp3", "dlBassMp3"],
  ["piano_mp3", "dlPianoMp3"],
  ["strings_mp3", "dlStringsMp3"],
  ["other_mp3", "dlOtherMp3"],
  ["crowd_mp3", "dlCrowdMp3"],
] as const;

/** 악기 분리 트랙(드럼·베이스·그 밖)과 보컬이 모두 있을 때만 4트랙 믹서. 예전 작업·일부만 있는 작업은 보컬/MR 믹서. */
export function hasStems(outputPaths: Record<string, string>): boolean {
  return ["vocals_mp3", "drums_mp3", "bass_mp3", "other_mp3"].every((k) => !!outputPaths[k]);
}

/** 믹서 트랙(있는 것만, 순서 고정). 4트랙이 다 없으면 빈 목록. 피아노·현악은 Stem v2(12-11) 이후 작업에만 있다. */
export function stemTracks(outputPaths: Record<string, string>): StemTrack[] {
  if (!hasStems(outputPaths)) return [];
  return STEM_ORDER.filter((k) => !!outputPaths[`${k}_mp3`]);
}

export type StemTrack = "vocals" | "drums" | "bass" | "piano" | "strings" | "other";
const STEM_ORDER: StemTrack[] = ["vocals", "drums", "bass", "piano", "strings", "other"];

export function resultDownloads(outputPaths: Record<string, string>, lang: Lang = "ko"): Download[] {
  const t = dict(lang).result;
  const list = DOWNLOAD_ORDER.filter(([key]) => outputPaths[key]).map(([key, label]) => ({ key, label: t[label], primary: false }));
  if (list.length) list[0].primary = true;
  return list;
}

const pct = (s: number, d: number) => Math.round((s / d) * 10000) / 100;

export function choirZones(report: Report): { leftPct: number; widthPct: number }[] {
  const d = report.duration_s;
  if (!(d > 0)) return [];
  return report.sections
    .filter((s) => s.kind === "choir")
    .map((s) => ({ leftPct: pct(s.start_s, d), widthPct: pct(s.end_s - s.start_s, d) }));
}

export function residualMarks(report: Report): { leftPct: number }[] {
  const d = report.duration_s;
  if (!(d > 0)) return [];
  return report.residual_spans.map((s) => ({ leftPct: pct((s.start_s + s.end_s) / 2, d) }));
}

export function processingMinutes(report: Report): number {
  const total = Object.values(report.timings_s).reduce((a, b) => a + b, 0);
  return Math.round((total / 60) * 10) / 10;
}

export function downsamplePeaks(samples: Float32Array, bars: number): number[] {
  const out = new Array<number>(bars).fill(0);
  if (!samples.length || bars <= 0) return out;
  const size = samples.length / bars;
  for (let b = 0; b < bars; b++) {
    const end = Math.min(samples.length, Math.floor((b + 1) * size));
    let max = 0;
    for (let i = Math.floor(b * size); i < end; i++) {
      const v = Math.abs(samples[i]);
      if (v > max) max = v;
    }
    out[b] = max;
  }
  const top = Math.max(...out);
  return top > 0 ? out.map((v) => v / top) : out;
}

export type ResultState = "ready" | "deleted" | "not_done";

export function resultState(
  job: { status: JobStatus; files_deleted_at: string | null; expires_at: string },
  now: Date,
): ResultState {
  if (job.status !== "done") return "not_done";
  if (job.files_deleted_at || new Date(job.expires_at).getTime() <= now.getTime()) return "deleted";
  return "ready";
}

/** 드래그로 여러 개를 놓아도 첫 파일만 쓴다 (한 번에 한 곡). */
export function pickDroppedFile(files: ArrayLike<File>): File | null {
  return files.length ? files[0] : null;
}

/** 대기·처리 중인 작업이 있을 때만 화면을 주기적으로 새로 고친다. */
export function shouldPoll(statuses: JobStatus[]): boolean {
  return statuses.some((s) => s === "queued" || s === "processing");
}

export const MAX_BARS = 120;
const BAR_MIN_PX = 1;
const BAR_GAP_PX = 2;

/** 파형 폭(px) 안에 들어가는 막대 수. 좁은 폰에서 가로로 넘치지 않게 한다. */
export function barCount(widthPx: number): number {
  const n = Math.floor((widthPx + BAR_GAP_PX) / (BAR_MIN_PX + BAR_GAP_PX));
  return Math.min(MAX_BARS, Math.max(1, n));
}

/** 두 재생의 어긋남 보정: 지금 듣지 않는(음소거된) 쪽만, 0.2초 넘게 어긋났을 때만 맞춘다. */
export const DRIFT_S = 0.2;
export function driftFix(
  restoredT: number,
  baselineT: number,
  mode: "restored" | "baseline",
): { target: "restored" | "baseline"; to: number } | null {
  if (Math.abs(restoredT - baselineT) <= DRIFT_S) return null;
  return mode === "restored" ? { target: "baseline", to: restoredT } : { target: "restored", to: baselineT };
}

/** 서명 URL 유효 시간(초): 파일이 지워질 때까지. 페이지를 오래 열어 두어도 받기가 된다. */
export function signedUrlTtl(expiresAtIso: string, now: Date): number {
  return Math.max(60, Math.floor((new Date(expiresAtIso).getTime() - now.getTime()) / 1000));
}

/** 믹서 한 줄(트랙)의 상태. volume은 0~1. */
export type Channel = { volume: number; mute: boolean; solo: boolean };
export type Track = "vocals" | "mr" | "drums" | "bass" | "piano" | "strings" | "other" | "crowd";

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/** 실제로 낼 음량: 뮤트가 가장 세고, 솔로가 하나라도 있으면 솔로 아닌 트랙은 끈다. master(전체 볼륨, 0~1)를 모든 트랙에 곱한다. */
export function trackGains<T extends string>(ch: Record<T, Channel>, master = 1): Record<T, number> {
  const entries = Object.entries(ch) as [T, Channel][];
  const anySolo = entries.some(([, c]) => c.solo);
  const m = clamp01(master);
  const gain = (c: Channel) => (c.mute || (anySolo && !c.solo) ? 0 : clamp01(c.volume) * m);
  return Object.fromEntries(entries.map(([k, c]) => [k, gain(c)])) as Record<T, number>;
}
