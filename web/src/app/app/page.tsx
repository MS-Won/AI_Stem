import { Suspense } from "react";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { ModelCredits } from "@/components/ModelCredits";
import { isWorkerAsleep, shouldPoll, type JobStatus } from "@/lib/job-view";
import { SignOutButton } from "./sign-out-button";
import { DropZone } from "./drop-zone";
import { JobCards, type JobCard } from "./job-cards";
import { AutoRefresh } from "./auto-refresh";
import { AnonStart } from "./anon-start";
import Link from "next/link";

export default function AppPage() {
  return (
    <Suspense fallback={<p className="p-8 text-text-sub">불러오는 중…</p>}>
      <Dashboard />
    </Suspense>
  );
}

async function Dashboard() {
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) return <AnonStart />;
  const isAnon = auth.user.is_anonymous ?? false;

  const [{ data: profile }, { data: rows }, { data: worker }] = await Promise.all([
    supabase.from("profiles").select("credits").eq("id", auth.user.id).single(),
    supabase
      .from("jobs")
      .select("id, status, original_name, started_at, error")
      .order("created_at", { ascending: false }),
    supabase.from("worker_status").select("last_seen").maybeSingle(),
  ]);
  const { data: flags } = await supabase.from("app_flags").select("beta").maybeSingle();
  const beta = flags?.beta ?? false;
  const credits = profile?.credits ?? 0;
  const jobs: JobCard[] = await Promise.all(
    ((rows ?? []) as Omit<JobCard, "queuePosition">[]).map(async (j) => ({
      ...j,
      queuePosition:
        j.status === "queued"
          ? ((await supabase.rpc("queue_position", { p_job_id: j.id })).data as number | null)
          : null,
    })),
  );
  const now = new Date();
  const statuses = jobs.map((j) => j.status as JobStatus);

  return (
    <>
      <SiteHeader>
        <span className="rounded-full border border-line px-3.5 py-2 text-text-sub">
          {beta ? (
            <>
              Beta · <strong className="text-text">무제한</strong>
            </>
          ) : (
            <>
              남은 곡 <strong className="text-text">{credits}</strong>
            </>
          )}
        </span>
        {isAnon ? (
          <Link href="/login?next=/app" className="text-text-sub underline">
            로그인
          </Link>
        ) : (
          <SignOutButton />
        )}
      </SiteHeader>
      <main className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col gap-10 px-4 pt-14 pb-20 sm:px-8">
        <h1 className="m-0 text-4xl font-extrabold tracking-tight sm:text-[44px]">MR 만들기</h1>
        <DropZone userId={auth.user.id} credits={credits} unlimited={beta} />
        <div className="flex items-start gap-3 rounded-[14px] border border-line px-5 py-4 text-sm leading-relaxed text-text-sub">
          <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="var(--text)" strokeWidth="2" className="mt-0.5 flex-none">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 8v5M12 16h.01" />
          </svg>
          <span>
            라이브 실황 음원은 일부 구간이 잠깐 끊겨 들릴 수 있어요. 스튜디오 음원에서 가장 좋은 결과가 나옵니다. 본인이
            사용 권한을 가진 음원만 올려 주세요. 올린 파일과 결과는 24시간 뒤 삭제됩니다.
            {isAnon && " 로그인하지 않으면 이 브라우저에서만 내 작업이 보입니다. 한 번에 3곡까지 대기열에 올릴 수 있어요."}
          </span>
        </div>
        <section className="flex flex-col gap-4">
          <h2 className="m-0 text-[22px] font-bold">내 작업</h2>
          <JobCards jobs={jobs} now={now} workerAsleep={isWorkerAsleep(worker?.last_seen ?? null, now)} />
        </section>
        <AutoRefresh active={shouldPoll(statuses)} />
      </main>
      <ModelCredits />
    </>
  );
}
