import { Suspense } from "react";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { ModelCredits } from "@/components/ModelCredits";
import {
  choirZones,
  processingMinutes,
  residualMarks,
  resultDownloads,
  resultState,
  signedUrlTtl,
  type JobStatus,
  type Report,
} from "@/lib/job-view";
import { ABPlayer } from "./ab-player";

export default function ResultPage({ params }: PageProps<"/app/jobs/[id]">) {
  return (
    <>
      <SiteHeader>
        <Link
          href="/app"
          className="inline-flex min-h-11 items-center rounded-full border border-line px-[18px] text-text no-underline"
        >
          새 곡 만들기
        </Link>
      </SiteHeader>
      <main className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col gap-8 px-4 pt-12 pb-20 sm:px-8">
        <Suspense fallback={<p className="text-text-sub">불러오는 중…</p>}>
          <Result params={params} />
        </Suspense>
      </main>
      <ModelCredits />
    </>
  );
}

type JobRow = {
  id: string;
  status: JobStatus;
  original_name: string;
  output_paths: Record<string, string> | null;
  report: Report | null;
  error: string | null;
  expires_at: string;
  files_deleted_at: string | null;
};

const EXT: Record<string, string> = {
  mr_restored_wav: "wav",
  mr_restored_flac: "flac",
  mr_restored_mp3: "mp3",
  mr_baseline_mp3: "mp3",
};

function downloadName(original: string, key: string): string {
  const stem = original.replace(/\.[^.]+$/, "");
  const kind = key === "mr_baseline_mp3" ? "일반 분리 MR" : "MR";
  return `${stem} (${kind}).${EXT[key]}`;
}

async function Result({ params }: Pick<PageProps<"/app/jobs/[id]">, "params">) {
  const { id } = await params;
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) redirect("/app");

  const { data: job } = await supabase
    .from("jobs")
    .select("id, status, original_name, output_paths, report, error, expires_at, files_deleted_at")
    .eq("id", id)
    .maybeSingle<JobRow>();
  if (!job) notFound();

  const now = new Date();
  const state = resultState(job, now);
  const title = job.original_name.replace(/\.[^.]+$/, "");

  if (state !== "ready" || !job.output_paths || !job.report) {
    const msg =
      state === "deleted"
        ? "24시간이 지나 파일이 삭제되었습니다. 곡을 다시 올려 주세요."
        : job.status === "failed"
          ? (job.error ?? "처리하지 못했습니다.")
          : "아직 처리 중입니다. 끝나면 이 화면에서 들을 수 있습니다.";
    return (
      <div className="flex flex-col gap-4">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight break-words sm:text-[40px]">{title}</h1>
        <p className="text-text-sub">{msg}</p>
        <Link href="/app" className="text-accent">
          작업 목록으로
        </Link>
      </div>
    );
  }

  const paths = job.output_paths;
  const report = job.report;
  const results = supabase.storage.from("results");
  const ttl = signedUrlTtl(job.expires_at, now); // 파일이 지워질 때까지 유효
  const sign = async (path: string, download?: string) =>
    (await results.createSignedUrl(path, ttl, download ? { download } : undefined)).data?.signedUrl ?? null;

  const [restoredUrl, baselineUrl] = await Promise.all([sign(paths.mr_restored_mp3), sign(paths.mr_baseline_mp3)]);
  const downloads = await Promise.all(
    resultDownloads(paths).map(async (d) => ({
      ...d,
      url: await sign(paths[d.key], downloadName(job.original_name, d.key)),
    })),
  );
  const hoursLeft = Math.max(1, Math.ceil((new Date(job.expires_at).getTime() - now.getTime()) / 3_600_000));
  const zones = choirZones(report);
  const marks = residualMarks(report);

  return (
    <>
      <div className="flex flex-col gap-2">
        <span className="font-mono text-xs tracking-[0.14em] text-accent">완료 · {hoursLeft}시간 뒤 자동 삭제</span>
        <h1 className="m-0 text-3xl font-extrabold tracking-tight break-words sm:text-[40px]">{title}</h1>
      </div>

      {restoredUrl && baselineUrl ? (
        <ABPlayer
          jobId={job.id}
          restoredUrl={restoredUrl}
          baselineUrl={baselineUrl}
          zones={zones}
          marks={marks}
          durationS={report.duration_s}
        />
      ) : (
        <p className="text-text-sub">재생 파일을 불러오지 못했습니다. 새로고침해 주세요.</p>
      )}

      <p className="text-sm leading-relaxed text-text-sub">
        일반 분리는 합창 구간에서 반주가 비어 들립니다. 복구본은 그 구간의 반주를 원곡 믹스에서 다시 채웠습니다.
      </p>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label="합창 구간" value={`${zones.length}곳`} />
        <Stat label="보컬 의심 구간" value={`${marks.length}곳`} />
        <Stat label="처리 시간" value={`${processingMinutes(report)}분`} />
      </section>

      <section className="flex flex-col gap-4">
        <h2 className="m-0 text-[22px] font-bold">받기</h2>
        <div className="flex flex-wrap gap-3">
          {downloads.map((d) =>
            d.url ? (
              <a key={d.key} href={d.url} className={downloadClass(d.key, d.primary)}>
                {d.primary && (
                  <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.2">
                    <path d="M12 4v12M7 11l5 5 5-5M5 20h14" />
                  </svg>
                )}
                {d.label}
              </a>
            ) : null,
          )}
        </div>
        {report.lossless_omitted && (
          <p className="text-sm text-text-sub">곡이 길어 무손실 파일은 제공하지 않습니다. MP3 320k를 받아 주세요.</p>
        )}
      </section>
    </>
  );
}

function downloadClass(key: string, primary: boolean): string {
  const base = "inline-flex min-h-[52px] items-center gap-2.5 rounded-full px-[26px] no-underline";
  if (primary) return `${base} bg-accent font-bold text-on-accent`;
  if (key === "mr_baseline_mp3") return `${base} border border-line text-text-sub`;
  return `${base} border border-text font-semibold text-text`;
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-1.5 border-t border-text pt-5">
      <span className="text-sm text-ink-dimmer">{label}</span>
      <span className="text-[32px] font-extrabold">{value}</span>
    </div>
  );
}
