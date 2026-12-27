import { Suspense } from "react";
import type { Metadata } from "next";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { UploadTips } from "@/components/UploadTips";
import { ModelCredits } from "@/components/ModelCredits";
import { isWorkerAsleep, shouldPoll, type JobStatus } from "@/lib/job-view";
import { SignOutButton } from "./sign-out-button";
import { DropZone } from "./drop-zone";
import { JobCards } from "./job-cards";
import { JobTable, type JobRow } from "./job-table";
import { appViewOf, listHref, statusFilterOf, uploadHref, uploadViewJobs } from "@/lib/job-list";
import { AutoRefresh } from "./auto-refresh";
import { AnonStart } from "./anon-start";
import Link from "next/link";
import { appHeading, appLoginHref, appToolOf, dict, type AppTool } from "@/lib/dict";
import { requestLang } from "@/lib/lang-server";
import { privateMetadata } from "@/lib/page-meta";

/** 탭 제목도 들어온 메뉴를 따른다(대표 12-26: 메뉴 = 제목). 검색 제외는 그대로. */
export async function generateMetadata({ searchParams }: Pick<PageProps<"/app">, "searchParams">): Promise<Metadata> {
  const [lang, sp] = await Promise.all([requestLang(), searchParams]);
  return privateMetadata(appHeading(lang, appToolOf(sp.tool)).h1);
}

export default function AppPage({ searchParams }: PageProps<"/app">) {
  return (
    <Suspense fallback={<p className="p-8 text-text-sub">불러오는 중입니다, 잠시만 기다려 주세요…</p>}>
      <Dashboard searchParams={searchParams} />
    </Suspense>
  );
}

async function Dashboard({ searchParams }: Pick<PageProps<"/app">, "searchParams">) {
  const lang = await requestLang();
  const t = dict(lang).app;
  const sp = await searchParams;
  const tool: AppTool = appToolOf(sp.tool);
  const view = appViewOf(sp.view);
  const filter = statusFilterOf(sp.status);
  const heading = appHeading(lang, tool);
  await connection(); // 요청 때만 렌더링(미리 렌더링 중 Supabase 세션 확인·현재 시각이 Date.now()를 불러 콘솔 오류)
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) return <AnonStart lang={lang} />;
  const isAnon = auth.user.is_anonymous ?? false;

  const [{ data: profile }, { data: rows }, { data: worker }] = await Promise.all([
    supabase.from("profiles").select("credits").eq("id", auth.user.id).single(),
    supabase
      .from("jobs")
      .select("id, status, original_name, started_at, error, tool, crowd, files_deleted_at, expires_at, created_at")
      .order("created_at", { ascending: false }),
    supabase.from("worker_status").select("last_seen").maybeSingle(),
  ]);
  const { data: flags } = await supabase.from("app_flags").select("beta").maybeSingle();
  const beta = flags?.beta ?? false;
  const credits = profile?.credits ?? 0;
  const jobs: JobRow[] = await Promise.all(
    ((rows ?? []) as Omit<JobRow, "queuePosition">[]).map(async (j) => ({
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
      <SiteHeader lang={lang} showAuth={false}>
        <div role="group" aria-label={t.viewLabel} className="flex items-center gap-1 rounded-full border border-line p-1 text-xs">
          {([["upload", uploadHref(tool), t.viewUpload], ["jobs", listHref("all", tool), t.viewJobs]] as const).map(([v, href, label]) => (
            <Link
              key={v}
              href={href}
              aria-current={view === v ? "page" : undefined}
              className={`inline-flex min-h-8 items-center gap-1.5 rounded-full px-3 font-semibold no-underline ${view === v ? "bg-text text-bg" : "text-ink-dim hover:text-text"}`}
            >
              {label}
              {v === "jobs" && jobs.length > 0 && <span className="font-mono opacity-70">{jobs.length}</span>}
            </Link>
          ))}
        </div>
        <span className="rounded-full border border-line px-3.5 py-2 text-text-sub">
          {beta ? (
            <>
              Beta · <strong className="text-text">{t.unlimited}</strong>
            </>
          ) : (
            <>
              {t.creditsLeft} <strong className="text-text">{credits}</strong>
            </>
          )}
        </span>
        {isAnon ? (
          <Link href={appLoginHref(tool)} className="text-text-sub underline">
            {t.login}
          </Link>
        ) : (
          <SignOutButton label={t.logout} />
        )}
      </SiteHeader>
      <main lang={lang} className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col gap-10 px-4 pt-14 pb-20 sm:px-8">
        {view === "jobs" ? (
          <>
            <h1 className="m-0 text-4xl font-extrabold tracking-tight sm:text-[44px]">{t.viewJobs}</h1>
            <JobTable jobs={jobs} now={now} filter={filter} tool={tool} lang={lang} />
          </>
        ) : (
          <>
            <div className="flex flex-col gap-3">
              <h1 className="m-0 text-4xl font-extrabold tracking-tight sm:text-[44px]">{heading.h1}</h1>
              {heading.sub && <p className="m-0 text-base leading-relaxed text-text-sub">{heading.sub}</p>}
            </div>
            <UploadTips lang={lang} />
            <DropZone userId={auth.user.id} credits={credits} unlimited={beta} lang={lang} tool={tool} />
            <div className="flex items-start gap-3 rounded-[14px] border border-line px-5 py-4 text-sm leading-relaxed text-text-sub">
              <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="var(--text)" strokeWidth="2" className="mt-0.5 flex-none">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 8v5M12 16h.01" />
              </svg>
              <span>
                {t.notice}
                {isAnon && t.anonNotice}
              </span>
            </div>
            {jobs.length > 0 && (
              <section className="flex flex-col gap-4">
                <div className="flex flex-wrap items-baseline justify-between gap-3">
                  <h2 className="m-0 text-[22px] font-bold">{t.myJobs}</h2>
                  <Link href={listHref("all", tool)} className="text-sm text-text-sub underline underline-offset-4 hover:text-accent">
                    {t.seeAll} →
                  </Link>
                </div>
                <JobCards jobs={uploadViewJobs(jobs, now)} now={now} workerAsleep={isWorkerAsleep(worker?.last_seen ?? null, now)} lang={lang} />
              </section>
            )}
          </>
        )}
        <AutoRefresh active={shouldPoll(statuses)} />
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}
