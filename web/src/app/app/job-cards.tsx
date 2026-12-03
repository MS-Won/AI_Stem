import Link from "next/link";
import { estimateProgress, type JobStatus } from "@/lib/job-view";
import { dict, fill, type Dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { CancelButton } from "./cancel-button";

export type JobCard = {
  id: string;
  status: JobStatus;
  original_name: string;
  started_at: string | null;
  error: string | null;
  queuePosition: number | null;
};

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
    job.status === "queued"
      ? fill(t.queued, { n: job.queuePosition ?? 1, m: p.remainingMin * (job.queuePosition ?? 1) })
      : fill(t.remaining, { m: p.remainingMin });
  return (
    <div className="flex flex-col gap-6 rounded-[20px] border border-line bg-surface p-5 sm:p-7">
      <div className="flex flex-wrap items-baseline justify-between gap-3">
        <span className="text-lg font-bold break-all sm:text-xl">{job.original_name}</span>
        <span className="font-mono text-[13px] text-ink-dimmer">{meta}</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-line">
        <div className="h-full rounded-full bg-accent" style={{ width: `${Math.round(p.fraction * 100)}%` }} />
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
        if (job.status === "queued" || job.status === "processing")
          return <ActiveCard key={job.id} job={job} now={now} workerAsleep={workerAsleep} t={t} />;
        if (job.status === "done")
          return (
            <Link
              key={job.id}
              href={`/app/jobs/${job.id}`}
              className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] border border-line px-5 py-5 text-text no-underline sm:px-7"
            >
              <span className="text-[17px] font-semibold break-all">{job.original_name}</span>
              <span className="inline-flex items-center gap-2 text-sm font-bold text-accent">
                {t.done}
                <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d="M5 12h14M13 6l6 6-6 6" />
                </svg>
              </span>
            </Link>
          );
        if (job.status === "canceled")
          return (
            <div key={job.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[20px] border border-line px-5 py-5 opacity-70 sm:px-7">
              <span className="text-[17px] font-semibold break-all text-text-sub">{job.original_name}</span>
              <span className="text-sm text-ink-dimmer">{t.canceled}</span>
            </div>
          );
        return (
          <div key={job.id} className="flex flex-col gap-1 rounded-[20px] border border-line px-5 py-5 sm:px-7">
            <span className="text-[17px] font-semibold break-all">{job.original_name}</span>
            <span className="text-sm text-text-sub">{t.failed} · {job.error ?? t.failedDefault}</span>
          </div>
        );
      })}
    </div>
  );
}
