import Link from "next/link";
import { estimateProgress, resultState } from "@/lib/job-view";
import { dict, fill, type AppTool, type Dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { countJobs, filterJobs, jobFilterOf, listHref, STATUS_FILTERS, type StatusFilter } from "@/lib/job-list";
import { jobCardKind } from "@/lib/job-names";
import { CancelButton } from "./cancel-button";
import { JobName } from "./job-name";
import type { JobCard } from "./job-cards";

export type JobRow = JobCard & { created_at: string };

function when(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(lang === "en" ? "en-US" : "ko-KR", {
    timeZone: "Asia/Seoul",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

const PILL: Record<string, string> = {
  active: "border-accent text-accent",
  done: "border-line text-text",
  failed: "border-line text-ink-dimmer",
};

function Status({ job, now, t }: { job: JobRow; now: Date; t: Dict["jobs"] }) {
  const kind = jobCardKind(job, now);
  const label =
    kind === "active"
      ? job.status === "queued"
        ? fill(t.stQueued, { n: job.queuePosition ?? 1 })
        : fill(t.stRunning, { p: Math.round(estimateProgress(job.status, job.started_at, now).fraction * 100) })
      : kind === "done"
        ? t.stDone
        : kind === "expired"
          ? t.stExpired
          : kind === "canceled"
            ? t.stCanceled
            : t.stFailed;
  return (
    <span className="flex flex-col gap-1">
      <span className={`inline-flex w-fit items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${PILL[jobFilterOf(job, now)]}`}>
        {kind === "active" && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" aria-hidden="true" />}
        {label}
      </span>
      {kind === "failed" && <span className="text-xs text-ink-dimmer">{job.error ?? t.failedDefault}</span>}
    </span>
  );
}

function Keep({ job, now, t }: { job: JobRow; now: Date; t: Dict["jobs"] }) {
  const s = resultState(job, now);
  if (s === "deleted") return <>{t.keepGone}</>;
  const h = Math.max(1, Math.ceil((new Date(job.expires_at).getTime() - now.getTime()) / 3_600_000));
  return <>{fill(t.keepLeft, { h })}</>;
}

/** 작업 목록 표(대표 지시 12-13, 텍스트 상자 목록 → 표). 위에 상태별 걸러 보기, 새 작업이 맨 위. */
export function JobTable({
  jobs,
  now,
  filter,
  tool,
  lang,
}: {
  jobs: JobRow[];
  now: Date;
  filter: StatusFilter;
  tool: AppTool;
  lang: Lang;
}) {
  const t = dict(lang).jobs;
  const counts = countJobs(jobs, now);
  const rows = filterJobs(jobs, filter, now);
  const th = "px-3 py-2.5 text-left font-mono text-[11px] font-semibold tracking-wide text-ink-dimmer uppercase";
  return (
    <div className="flex flex-col gap-4">
      <nav aria-label={t.colStatus} className="flex flex-wrap gap-2">
        {STATUS_FILTERS.map((f) => (
          <Link
            key={f}
            href={listHref(f, tool)}
            aria-current={f === filter ? "page" : undefined}
            className={`min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-semibold no-underline ${
              f === filter ? "border-text bg-text text-bg" : "border-line text-ink-dim hover:text-text"
            }`}
          >
            {t.filters[f]} <span className="font-mono text-xs opacity-70">{counts[f]}</span>
          </Link>
        ))}
      </nav>
      {rows.length === 0 ? (
        <p className="rounded-2xl border border-line px-5 py-8 text-center text-text-sub">
          {jobs.length === 0 ? t.empty : t.emptyFilter}
        </p>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-line">
          <table className="w-full border-collapse text-sm">
            <thead className="bg-surface">
              <tr className="border-b border-line">
                <th className={th}>{t.colName}</th>
                <th className={`${th} hidden sm:table-cell`}>{t.colTool}</th>
                <th className={th}>{t.colStatus}</th>
                <th className={`${th} hidden md:table-cell`}>{t.colDate}</th>
                <th className={`${th} hidden md:table-cell`}>{t.colKeep}</th>
                <th className={th}>
                  <span className="sr-only">{t.viewResult}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((job) => {
                const kind = jobCardKind(job, now);
                const dim = kind === "expired" || kind === "canceled" || kind === "failed";
                return (
                  <tr key={job.id} className="border-b border-line last:border-b-0 align-middle">
                    <td className="max-w-[260px] px-3 py-3 sm:max-w-[360px]">
                      <JobName id={job.id} name={job.original_name} className={`block truncate font-semibold ${dim ? "text-text-sub" : ""}`} />
                      <span className="text-xs text-ink-dimmer sm:hidden">
                        {job.tool === "stem" ? t.toolStem : t.toolMr} · {when(job.created_at, lang)}
                      </span>
                    </td>
                    <td className="hidden px-3 py-3 whitespace-nowrap text-text-sub sm:table-cell">
                      {job.tool === "stem" ? t.toolStem : t.toolMr}
                    </td>
                    <td className="px-3 py-3">
                      <Status job={job} now={now} t={t} />
                    </td>
                    <td className="hidden px-3 py-3 font-mono text-xs whitespace-nowrap text-text-sub md:table-cell">{when(job.created_at, lang)}</td>
                    <td className="hidden px-3 py-3 font-mono text-xs whitespace-nowrap text-text-sub md:table-cell">
                      {kind === "done" || kind === "expired" ? <Keep job={job} now={now} t={t} /> : "—"}
                    </td>
                    <td className="px-3 py-3 text-right whitespace-nowrap">
                      {kind === "done" ? (
                        <Link href={`/app/jobs/${job.id}`} className="inline-flex min-h-9 items-center rounded-full bg-accent px-4 text-sm font-bold text-on-accent no-underline">
                          {t.viewResult}
                        </Link>
                      ) : kind === "active" ? (
                        <CancelButton jobId={job.id} t={t} />
                      ) : null}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
