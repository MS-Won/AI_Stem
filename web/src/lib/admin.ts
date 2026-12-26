import { planOf, type WeddingSettings } from "@/lib/wedding";

const TOOL: Record<string, string> = { mr: "MR 분리", stem: "악기 분리", score: "악보" };
const PLAN: Record<string, string> = { basic: "Basic", advanced: "Advanced", pro: "Pro" };
const STATUS: Record<string, string> = { queued: "대기", processing: "처리 중", done: "완료", failed: "실패", canceled: "취소" };

export const toolLabel = (tool: string) => TOOL[tool] ?? tool;

/** 파일이 지워져도 이름은 그대로. 12-16 이전 작업은 처리방침대로 이름이 이미 지워졌다. */
export function adminName(name: string): string {
  if (/^\(삭제됨\)(\.[A-Za-z0-9]{1,5})?$/.test(name)) return "(이름 보관 안 함 · 12-16 이전 작업)";
  return name.replace(/^\(삭제됨\) /, "");
}

/** 작업목록 칸: Lab은 MR 분리·악기 분리, Wedding은 요금제. 테스트 계정은 (test). */
export function jobKind(r: { tool: string; settings: WeddingSettings | null; pro_requests: number; is_test: boolean }): string {
  const base = r.tool === "wedding" ? PLAN[r.pro_requests > 0 ? "pro" : r.settings ? planOf(r.settings) : "basic"] : toolLabel(r.tool);
  return r.is_test ? `${base} (test)` : base;
}

/** 상태 칸: 파일이 지워졌으면 '완료(삭제)'처럼. */
export function statusText(status: string, deleted: boolean): string {
  const s = STATUS[status] ?? status;
  return deleted ? `${s}(삭제)` : s;
}

/** 요청사항 남은 기한(파일 삭제까지). */
export function remaining(iso: string, now: number): string {
  const ms = new Date(iso).getTime() - now;
  if (ms <= 0) return "기한 지남 (파일 삭제됨)";
  const h = Math.floor(ms / 3_600_000);
  return h >= 24 ? `${Math.floor(h / 24)}일 ${h % 24}시간 남음` : h >= 1 ? `${h}시간 남음` : `${Math.ceil(ms / 60_000)}분 남음`;
}
