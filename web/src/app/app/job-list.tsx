const STATUS_LABEL: Record<string, string> = {
  queued: "처리 대기 중",
  processing: "처리 중",
  done: "완료",
  failed: "실패",
};

export type JobRow = { id: string; status: string; original_name: string; created_at: string };

export function JobList({ jobs }: { jobs: JobRow[] }) {
  if (jobs.length === 0) return <p className="text-text-sub">아직 만든 MR이 없습니다.</p>;
  return (
    <ul className="flex flex-col divide-y divide-line rounded-2xl border border-line bg-surface">
      {jobs.map((job) => (
        <li key={job.id} className="flex items-center justify-between gap-4 px-6 py-4">
          <div className="min-w-0">
            <p className="truncate">{job.original_name}</p>
            <p className="font-mono text-xs text-text-sub">
              {new Date(job.created_at).toLocaleString("ko-KR", { timeZone: "Asia/Seoul" })}
            </p>
          </div>
          <span className={`shrink-0 text-sm ${job.status === "done" ? "text-accent" : "text-text-sub"}`}>
            {STATUS_LABEL[job.status] ?? job.status}
          </span>
        </li>
      ))}
    </ul>
  );
}
