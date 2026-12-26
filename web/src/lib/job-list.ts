// /app 화면 나누기(대표 UI 점검 2026-12-13): 오른쪽 위 선택 버튼으로 '업로드'와 '작업 목록'을 오간다.
// 작업 목록은 표로, 작업 중/완료/실패로 걸러 본다. 순서는 DB가 준 대로(새 작업이 위).
import type { AppTool } from "@/lib/dict";
import { jobCardKind } from "@/lib/job-names";
import type { JobStatus } from "@/lib/job-view";

export type AppView = "upload" | "jobs";
export type JobFilter = "active" | "done" | "failed";
export type StatusFilter = "all" | JobFilter;
export const STATUS_FILTERS: StatusFilter[] = ["all", "active", "done", "failed"];

type J = { status: JobStatus; files_deleted_at: string | null; expires_at: string };

const one = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v);

export function appViewOf(v: string | string[] | undefined): AppView {
  return one(v) === "jobs" ? "jobs" : "upload";
}

export function statusFilterOf(v: string | string[] | undefined): StatusFilter {
  const s = one(v);
  return STATUS_FILTERS.includes(s as StatusFilter) ? (s as StatusFilter) : "all";
}

/** 대기·처리 중 = 작업 중, 완료(파일이 지워졌어도) = 완료, 실패·취소 = 실패. */
export function jobFilterOf(job: J, now: Date): JobFilter {
  const k = jobCardKind(job, now);
  if (k === "active") return "active";
  if (k === "done" || k === "expired") return "done";
  return "failed";
}

export function filterJobs<T extends J>(jobs: T[], f: StatusFilter, now: Date): T[] {
  return f === "all" ? jobs : jobs.filter((j) => jobFilterOf(j, now) === f);
}

export function countJobs(jobs: J[], now: Date): Record<StatusFilter, number> {
  const c = { all: jobs.length, active: 0, done: 0, failed: 0 };
  for (const j of jobs) c[jobFilterOf(j, now)] += 1;
  return c;
}

/** 목록 주소. 도구(악기 분리·악보)는 업로드 화면으로 돌아갈 때를 위해 남긴다. */
export function listHref(f: StatusFilter, tool: AppTool): string {
  const q = new URLSearchParams({ view: "jobs" });
  if (f !== "all") q.set("status", f);
  if (tool !== "mr") q.set("tool", tool);
  return `/app?${q.toString()}`;
}

export function uploadHref(tool: AppTool): string {
  return tool === "mr" ? "/app" : `/app?tool=${tool}`;
}

/** 업로드 화면의 '내 작업': 작업 중인 것은 모두, 나머지는 최근 것으로 채워 3개까지. 순서는 그대로. */
export function uploadViewJobs<T extends J>(jobs: T[], now: Date, max = 3): T[] {
  const active = new Set(jobs.filter((j) => jobFilterOf(j, now) === "active"));
  let room = Math.max(0, max - active.size);
  return jobs.filter((j) => {
    if (active.has(j)) return true;
    if (room > 0) {
      room -= 1;
      return true;
    }
    return false;
  });
}
