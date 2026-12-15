import { Suspense } from "react";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { connection } from "next/server";
import type { Metadata } from "next";
import { createClient } from "@/lib/supabase/server";
import { signedUrlTtl } from "@/lib/job-view";
import { settingsFrom, planOf, fmtTime } from "@/lib/wedding";
import { AutoRefresh } from "../../../app/auto-refresh";
import { MakeShell } from "../shell";
import { WeddingEditor } from "./editor";
import { KAKAOPAY_URL } from "@/lib/donate";
import { FeedbackBox } from "./feedback";
import { DownloadButton } from "./download";
import { ShareButton } from "./share";

export const metadata: Metadata = { title: "축가 MR 만들기 · Ladida Wedding", robots: { index: false, follow: false } };

export default function WeddingJobPage({ params, searchParams }: PageProps<"/wedding/make/[id]">) {
  return (
    <Suspense fallback={<MakeShell step={2}><p className="muted">불러오는 중…</p></MakeShell>}>
      <Body params={params} searchParams={searchParams} />
    </Suspense>
  );
}

type Render = { id: number; status: string; key: number; outputs: Record<string, string> | null; error: string | null; created_at: string };

const FILES: { key: string; title: string; desc: (k: number) => string; ext: string }[] = [
  { key: "mr_wav", title: "본식용 MR", desc: (k) => `${keyText(k)} · 식장 스피커에 맞춘 음량 · 가장 좋은 음질`, ext: "wav" },
  { key: "mr_mp3", title: "본식용 MR (MP3)", desc: (k) => `${keyText(k)} · 휴대폰에 담기 좋은 크기`, ext: "mp3" },
  { key: "guide_mp3", title: "연습용 MR", desc: () => "원곡 보컬 볼륨을 낮춰 따라 부르기 좋아요", ext: "mp3" },
  { key: "spare_mp3", title: "한 키 낮은 MR", desc: (k) => `${keyText(k - 1)} · 당일 컨디션 대비`, ext: "mp3" },
];

function keyText(k: number) {
  return k === 0 ? "원래 키" : `키 ${k > 0 ? "+" : "−"}${Math.abs(k)}`;
}

async function Body({ params, searchParams }: Pick<PageProps<"/wedding/make/[id]">, "params" | "searchParams">) {
  const { id } = await params;
  // 단계는 한 화면씩: 조정(2) → 만드는 중(3) → 받기(4). 받기 화면에서 '다시 고치기'를 누르면 ?edit=1로 조정 화면.
  const editing = (await searchParams).edit === "1";
  await connection();
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) redirect("/wedding/make");
  const { data: job } = await supabase
    .from("jobs")
    .select("id, status, tool, original_name, output_paths, report, error, expires_at, files_deleted_at")
    .eq("id", id)
    .maybeSingle();
  if (!job) notFound();
  if (job.tool !== "wedding") redirect(`/app/jobs/${id}`);

  if (job.status === "queued" || job.status === "processing") {
    return (
      <MakeShell step={1}>
        <section className="card">
          <div className="wait">
            <div className="ring" aria-hidden="true" />
            <div style={{ flex: 1 }}>
              <h2 style={{ margin: 0 }}>{job.status === "queued" ? "차례를 기다리고 있어요" : "보컬을 제거하고 있어요"}</h2>
              <div className="muted">
                「{job.original_name}」 · 보통 2~4분 걸려요. 이 창을 닫아도 <Link href="/wedding/make">내 축가</Link>에서 이어 볼 수 있어요.
              </div>
              <div className="bar" role="progressbar" aria-label="처리 중" />
            </div>
          </div>
        </section>
        <AutoRefresh active />
      </MakeShell>
    );
  }
  if (job.status !== "done" || job.files_deleted_at || !job.output_paths || !job.report) {
    return (
      <MakeShell step={1}>
        <section className="card">
          <h2>{job.files_deleted_at ? "보관 기간이 지나 파일이 지워졌어요" : "MR을 만들지 못했어요"}</h2>
          <p className="lead">{job.files_deleted_at ? "다시 올려 주시면 새로 만들어 드려요." : "파일이 손상됐거나 너무 길 수 있어요. 다른 파일로 다시 시도해 주세요."}</p>
          <Link className="btn fill" href="/wedding/make">
            다시 올리기
          </Link>
        </section>
      </MakeShell>
    );
  }

  const paths = job.output_paths as Record<string, string>;
  const duration = (job.report as { duration_s: number }).duration_s;
  const [{ data: draft }, { data: renders }] = await Promise.all([
    supabase.from("wedding_drafts").select("settings").eq("job_id", id).maybeSingle(),
    supabase.from("render_requests").select("id, status, key, outputs, error, created_at").eq("job_id", id).order("created_at", { ascending: false }).limit(1),
  ]);
  const settings = settingsFrom(draft?.settings, duration);
  const render = (renders?.[0] ?? null) as Render | null;
  const results = supabase.storage.from("results");
  const ttl = signedUrlTtl(job.expires_at, new Date());
  const sign = async (p: string | undefined, download?: string) =>
    p ? ((await results.createSignedUrl(p, ttl, download ? { download } : undefined)).data?.signedUrl ?? null) : null;
  const [mrUrl, vocalsUrl] = await Promise.all([sign(paths.mr_preview_mp3), sign(paths.vocals_preview_mp3)]);
  const base = job.original_name.replace(/\.[^.]+$/, "");
  const busy = render && (render.status === "queued" || render.status === "processing");
  const plan = planOf(settings);
  const files =
    render?.status === "done" && render.outputs
      ? (
          await Promise.all(
            FILES.filter((f) => render.outputs![f.key] && (f.key !== "spare_mp3" || plan === "advanced")).map(async (f) => ({
              ...f,
              url: await sign(render.outputs![f.key]),
              name: `${base} ${f.title.replace(" (MP3)", "")} (${keyText(f.key === "spare_mp3" ? render.key - 1 : render.key)}).${f.ext}`,
            })),
          )
        ).filter((f) => f.url)
      : [];

  if (busy) {
    return (
      <MakeShell step={3}>
        <section className="card">
          <div className="label" style={{ color: "var(--accent)" }}>
            Step 3
          </div>
          <div className="wait">
            <div className="ring" aria-hidden="true" />
            <div style={{ flex: 1 }}>
              <h2 style={{ margin: 0 }}>완성본을 만들고 있어요</h2>
              <div className="muted">
                「{job.original_name}」 · 보통 30초쯤 걸려요. 끝나면 이 화면이 받기 화면으로 바뀌어요.
              </div>
              <div className="bar" role="progressbar" aria-label="만드는 중" />
            </div>
          </div>
        </section>
        <AutoRefresh active />
      </MakeShell>
    );
  }

  if (files.length === 0 || editing) {
    return (
      <MakeShell step={2}>
        <WeddingEditor jobId={id} name={job.original_name} duration={duration} mrUrl={mrUrl} vocalsUrl={vocalsUrl} initial={settings} rendering={false} />
        {render?.status === "failed" && (
          <p role="alert" style={{ color: "var(--accent)" }}>
            완성본을 만들지 못했어요. 설정을 확인하고 다시 눌러 주세요.
          </p>
        )}
      </MakeShell>
    );
  }

  return (
    <MakeShell step={4}>
      {(
        <>
          <div className="state-tag" id="get">완성됐어요</div>
          <section className="card">
            <div className="label" style={{ color: "var(--accent)" }}>
              Step 4
            </div>
            <h2>MR 세트를 받아 가세요</h2>
            <p className="lead">
              본식용 MR은 식장 담당자에게, 연습용 MR은 내 휴대폰에. 받는 파일은 모두 <b>고음질</b>(WAV 16-bit 44.1kHz · MP3 320kbps 스테레오)이에요. <span className="muted">완성본 길이 {fmtTime(totalOf(settings))} · 파일은 보관 기간이 지나면 지워져요.</span>
            </p>
            <ul className="files">
              {files.map((f, i) => (
                <li key={f.key} className={i === 0 ? "main" : undefined}>
                  <span className="ico" aria-hidden="true">
                    ♪
                  </span>
                  <div className="name">
                    <b>{f.title}</b>
                    <span>{f.desc(render!.key)}</span>
                  </div>
                  <div className="get">
                    <DownloadButton className={`btn${i === 0 ? " fill" : ""}`} url={f.url!} name={f.name}>
                      {f.ext.toUpperCase()}
                    </DownloadButton>
                  </div>
                </li>
              ))}
            </ul>
            <div className="tipbox">
              <b>식장 팁</b> · USB와 휴대폰에 두 곡 모두 담아 가세요. 리허설 때 식장 담당자와 한 번 맞춰 보면 안심이에요.
            </div>
            <div className="more">
              <span>MR을 다시 수정하고 싶은 경우 &lsquo;다시 고치기&rsquo; 버튼을 눌러 주세요. (Basic: 재편집 1회 · Advanced: 재편집 무제한)</span>
              <Link className="btn" href={`/wedding/make/${id}?edit=1`}>
                다시 고치기
              </Link>
            </div>
            <div className="tipbox" style={{ marginTop: 14, display: "flex", gap: 12, alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
              <span>
                <b>도움이 되셨나요?</b> · 지금은 Beta 기간이라 모든 서비스가 무료로 제공됩니다. 작은 후원금은 제가 더 좋은 서비스를 개발하는 데 너무나도 큰 도움이 됩니다.
              </span>
              <a className="btn" href={KAKAOPAY_URL} target="_blank" rel="noopener noreferrer">
                카카오페이로 후원하기
              </a>
            </div>
            <ShareButton />
            <FeedbackBox jobId={id} />
          </section>
        </>
      )}
    </MakeShell>
  );
}

function totalOf(s: { keep: [number, number][] }) {
  return s.keep.reduce((t, [a, b]) => t + b - a, 0);
}
