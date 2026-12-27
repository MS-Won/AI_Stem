import Link from "next/link";
import { estimateProgress, type JobStatus } from "@/lib/job-view";
import { dict, fill, jobToolLabel, type Dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { jobCardKind } from "@/lib/job-names";
import { CancelButton } from "./cancel-button";
import { JobName } from "./job-name";

export type JobCard = {
  id: string;
  status: JobStatus;
  original_name: string;
  started_at: string | null;
  error: string | null;
  tool: string;
  crowd?: boolean | null;
  files_deleted_at: string | null;
  expires_at: string;
  queuePosition: number | null;
};

/** 어느 메뉴에서 만든 작업인지(MR 분리 / 악기 분리 / 피아노 악보). */
function ToolBadge({ job, t }: { job: Pick<JobCard, "tool" | "crowd">; t: Dict["jobs"] }) {
  return (
    <span className="flex-none rounded-full border border-line px-2.5 py-0.5 text-xs font-semibold text-text-sub">
      {jobToolLabel(job, t)}
    </span>
  );
}

function Title({ job, t, dim = false }: { job: JobCard; t: Dict["jobs"]; dim?: boolean }) {
  return (
    <span className="flex min-w-0 items-center gap-2.5">
      <ToolBadge job={job} t={t} />
      <JobName id={job.id} name={job.original_name} className={`text-[17px] font-semibold break-all ${dim ? "text-text-sub" : ""}`} />
    </span>
  );
}

function StepIcon({ state }: { state: "done" | "now" | "todo" }) {
  if (state === "done")
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.2">
        <path d="M5 12l5 5 9-10" />
      </svg>
    );
  if (state === "now")
    return (
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.2">
        <circle cx="12" cy="12" r="8" />
        <circle cx="12" cy="12" r="3" fill="currentColor" />
      </svg>
    );
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="var(--wave-plain)" strokeWidth="2">
      <circle cx="12" cy="12" r="8" />
    </svg>
  );
}

function ActiveCard({ job, now, workerAsleep, t }: { job: JobCard; now: Date; workerAsleep: boolean; t: Dict["jobs"] }) {
  const p = estimateProgress(job.status, job.started_at, now);
  const meta =
    job.status === "queued" ? fill(t.queued, { n: job.queuePosition ?? 1 }) : fill(t.elapsed, { m: p.elapsedMin });
  return (
    <div className="flex flex-col gap-6 rounded-[20px] border border-line bg-surface p-5 sm:p-7">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <span className="flex min-w-0 items-center gap-2.5">
          <ToolBadge job={job} t={t} />
          <JobName id={job.id} name={job.original_name} className="text-lg font-bold break-all sm:text-xl" />
        </span>
        <span className="font-mono text-[13px] text-ink-dimmer">{meta}</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-line">
        <div
          className="relative h-full overflow-hidden rounded-full bg-accent transition-[width] duration-700 ease-out"
          style={{ width: `${Math.round(p.fraction * 100)}%` }}
        >
          {job.status === "processing" && (
            <span
              aria-hidden="true"
              className="absolute inset-0 animate-[progress-shimmer_1.6s_ease-in-out_infinite] bg-gradient-to-r from-transparent via-white/45 to-transparent"
            />
          )}
        </div>
      </div>
      <ol className="m-0 grid list-none grid-cols-2 gap-3 p-0 text-[15px] sm:grid-cols-5">
        {t.steps.map((label, i) => {
          const state = i < p.step ? "done" : i === p.step ? "now" : "todo";
          return (
            <li
              key={label}
              className={`flex items-center gap-2 ${state === "now" ? "font-bold text-accent" : state === "done" ? "text-text" : "text-ink-dimmer"}`}
            >
              <StepIcon state={state} />
              {label}
            </li>
          );
        })}
      </ol>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="m-0 text-sm leading-relaxed text-ink-dimmer">
          {job.status === "queued" && workerAsleep
            ? t.asleep
            : t.canClose}
        </p>
        <CancelButton jobId={job.id} t={t} />
      </div>
    </div>
  );
}

export function JobCards({
  jobs,
  now,
  workerAsleep,
  lang,
}: {
  jobs: JobCard[];
  now: Date;
  workerAsleep: boolean;
  lang: Lang;
}) {
  const t = dict(lang).jobs;
  if (jobs.length === 0) return <p className="text-text-sub">{t.empty}</p>;
  return (
    <div className="flex flex-col gap-4">
      {jobs.map((job) => {
        const kind = jobCardKind(job, now);
        if (kind === "active")
          return <ActiveCard key={job.id} job={job} now={now} workerAsleep={workerAsleep} t={t} />;
        if (kind === "done")
          return (
            <Link
              key={job.id}
              href={`/app/jobs/${job.id}`}
              className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] border border-line px-5 py-5 text-text no-underline sm:px-7"
            >
              <Title job={job} t={t} />
              <span className="inline-flex items-center gap-2 text-sm font-bold text-accent">
                {t.done}
                <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M5 12h14M13 6l6 6-6 6" />
                </svg>
              </span>
            </Link>
          );
        if (kind === "expired" || kind === "canceled")
          return (
            <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] border border-line px-5 py-5 opacity-70 sm:px-7">
              <Title job={job} t={t} dim />
              <span className="text-sm text-ink-dimmer">{kind === "expired" ? t.expired : t.canceled}</span>
            </div>
          );
        return (
          <div key={job.id} className="flex flex-col gap-1 rounded-[20px] border border-line px-5 py-5 sm:px-7">
            <Title job={job} t={t} />
            <span className="text-sm text-text-sub">{t.failed} · {job.error ?? t.failedDefault}</span>
          </div>
        );
      })}
    </div>
  );
}
