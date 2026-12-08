import { resultState, type JobStatus } from "@/lib/job-view";

// 내 작업 목록의 곡 이름. 서버는 파일을 지울 때 이름을 바꾼다:
// 2026-12-16(처리방침 개정 시행) 전 작업은 '(삭제됨).확장자', 그 뒤 작업은 '(삭제됨) 원래이름'.
// 이름이 지워진 예전 작업을 위해 이 브라우저(localStorage)에도 기억해 두고, 같은 기기에서는 보여 준다(대표 결정 2026-12-09).

export const NAMES_KEY = "ll_job_names";
export const MAX_REMEMBERED = 200;

const DELETED_PREFIX = "(삭제됨)";

export function isDeletedName(name: string): boolean {
  return name.startsWith(DELETED_PREFIX);
}

/** 지워지지 않은 이름을 기억에 더한다. 넘치면 오래된(앞쪽) 것부터 버린다. */
export function rememberNames(
  stored: Record<string, string>,
  jobs: { id: string; original_name: string }[],
): Record<string, string> {
  const out = { ...stored };
  for (const j of jobs) {
    if (isDeletedName(j.original_name) || out[j.id] === j.original_name) continue;
    delete out[j.id];
    out[j.id] = j.original_name;
  }
  const keys = Object.keys(out);
  for (const k of keys.slice(0, Math.max(0, keys.length - MAX_REMEMBERED))) delete out[k];
  return out;
}

export function displayName(id: string, serverName: string, stored: Record<string, string>): string {
  return isDeletedName(serverName) && stored[id] ? stored[id] : serverName;
}

export type JobCardKind = "active" | "done" | "expired" | "canceled" | "failed";

export function jobCardKind(
  job: { status: JobStatus; files_deleted_at: string | null; expires_at: string },
  now: Date,
): JobCardKind {
  if (job.status === "queued" || job.status === "processing") return "active";
  if (job.status === "done") return resultState(job, now) === "deleted" ? "expired" : "done";
  return job.status;
}

/** localStorage 읽기·쓰기(깨졌거나 막혀 있으면 빈 기억으로). */
export function loadNames(): Record<string, string> {
  try {
    const v = JSON.parse(localStorage.getItem(NAMES_KEY) ?? "{}");
    return v && typeof v === "object" && !Array.isArray(v) ? v : {};
  } catch {
    return {};
  }
}

export function saveNames(names: Record<string, string>): void {
  try {
    localStorage.setItem(NAMES_KEY, JSON.stringify(names));
  } catch {}
}
