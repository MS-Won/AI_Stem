// MR 키 조절(대표 승인 2026-12-08): 결과 화면에서 반음을 골라 워커에 요청한다.
// Beta 동안 무료·무제한. 결제 도입 시 유료 기능 후보.
// 범위는 DB(request_key_change)와 엔진(keyshift.py)의 -6..+6과 같게.
import type { Lang } from "@/lib/i18n";

export const KEY_MIN = -6;
export const KEY_MAX = 6;
export const KEY_POLL_MS = 3000;
/** 이보다 오래 기다리면 "처리기가 바쁘거나 꺼져 있을 수 있어요"를 보인다. */
export const KEY_STALL_MS = 3 * 60_000;

export function stepKey(n: number, delta: number): number {
  return Math.min(KEY_MAX, Math.max(KEY_MIN, n + delta));
}

export function keyLabel(n: number, lang: Lang): string {
  const sign = n > 0 ? `+${n}` : `${n}`;
  if (lang === "en") return n === 0 ? "Original key" : `${sign} semitone${Math.abs(n) === 1 ? "" : "s"}`;
  return n === 0 ? "원키" : `${sign}키`;
}

export function keyDownloadName(original: string, n: number, lang: Lang): string {
  const stem = original.replace(/\.[^.]+$/, "");
  return `${stem} (${lang === "en" ? "Instrumental" : "MR"} ${keyLabel(n, lang)}).mp3`;
}

export type KeyRow = { status: "queued" | "processing" | "done" | "failed"; output_path: string | null; created_at: string };
export type KeyState = "none" | "waiting" | "working" | "stalled" | "done" | "failed";

export function keyState(row: KeyRow | null, now: Date): KeyState {
  if (!row) return "none";
  if (row.status === "done") return row.output_path ? "done" : "failed";
  if (row.status === "failed") return "failed";
  if (now.getTime() - new Date(row.created_at).getTime() > KEY_STALL_MS) return "stalled";
  return row.status === "processing" ? "working" : "waiting";
}
