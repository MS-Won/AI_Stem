import { Suspense } from "react";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { ModelCredits } from "@/components/ModelCredits";
import {
  choirZones,
  stemTracks,
  processingMinutes,
  residualMarks,
  resultDownloads,
  resultState,
  signedUrlTtl,
  type JobStatus,
  type Report,
} from "@/lib/job-view";
import { ABPlayer } from "./ab-player";
import { KeyChange } from "./key-change";
import { ScoreSection, type ScoreView } from "./score-section";
import { scoreDownloads, scoreFileName, scorePages, scoreState, type ScoreKind, type ScoreReport } from "@/lib/score-view";
import type { KeyRow } from "@/lib/key-change";
import { dict, fill, type Dict } from "@/lib/dict";
import type { Lang } from "@/lib/i18n";
import { requestLang } from "@/lib/lang-server";
import { KAKAOPAY_URL } from "@/lib/donate";

export default function ResultPage({ params }: PageProps<"/app/jobs/[id]">) {
  return (
    <Suspense fallback={<p className="p-8 text-text-sub">…</p>}>
      <ResultShell params={params} />
    </Suspense>
  );
}

async function ResultShell({ params }: Pick<PageProps<"/app/jobs/[id]">, "params">) {
  const lang = await requestLang();
  const t = dict(lang);
  return (
    <>
      <SiteHeader lang={lang}>
        <Link
          href="/app"
          className="inline-flex min-h-11 items-center rounded-full border border-line px-[18px] text-text no-underline"
        >
          {t.result.newSong}
        </Link>
      </SiteHeader>
      <main lang={lang} className="mx-auto flex w-full max-w-[1120px] flex-1 flex-col gap-8 px-4 pt-12 pb-20 sm:px-8">
        <Suspense fallback={<p className="text-text-sub">{t.app.loading}</p>}>
          <Result params={params} lang={lang} />
        </Suspense>
      </main>
      <ModelCredits lang={lang} />
    </>
  );
}

type JobRow = {
  id: string;
  status: JobStatus;
  original_name: string;
  tool: string;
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
  vocals_mp3: "mp3",
  drums_mp3: "mp3",
  bass_mp3: "mp3",
  piano_mp3: "mp3",
  strings_mp3: "mp3",
  other_mp3: "mp3",
  crowd_mp3: "mp3",
};

function downloadName(original: string, key: string, t: Dict["result"]): string {
  const stem = original.replace(/\.[^.]+$/, "");
  const kinds: Record<string, string> = {
    mr_baseline_mp3: t.fileBaseline,
    vocals_mp3: t.fileVocals,
    drums_mp3: t.fileDrums,
    bass_mp3: t.fileBass,
    piano_mp3: t.filePiano,
    strings_mp3: t.fileStrings,
    other_mp3: t.fileOther,
    crowd_mp3: t.fileCrowd,
  };
  const kind = kinds[key] ?? t.fileMr;
  return `${stem} (${kind}).${EXT[key]}`;
}

async function Result({ params, lang }: Pick<PageProps<"/app/jobs/[id]">, "params"> & { lang: Lang }) {
  const t = dict(lang).result;
  const { id } = await params;
  // 요청 때만 렌더링한다. 미리 렌더링(prefetch) 단계에서 Supabase 세션 확인과 현재 시각이 Date.now()를 불러 콘솔 오류가 났다.
  await connection();
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) redirect("/app");

  const { data: job } = await supabase
    .from("jobs")
    .select("id, status, original_name, tool, output_paths, report, error, expires_at, files_deleted_at")
    .eq("id", id)
    .maybeSingle<JobRow>();
  if (!job) notFound();

  const now = new Date();
  const state = resultState(job, now);
  const title = job.original_name.replace(/\.[^.]+$/, "");

  if (state !== "ready" || !job.output_paths || !job.report) {
    const msg =
      state === "deleted"
        ? t.deleted
        : job.status === "canceled"
          ? t.canceled
          : job.status === "failed"
          ? (job.error ?? dict(lang).jobs.failedDefault)
          : t.notDone;
    return (
      <div className="flex flex-col gap-4">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight break-words sm:text-[40px]">{title}</h1>
        <p className="text-text-sub">{msg}</p>
        <Link href="/app" className="text-accent">
          {t.backToList}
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

  const tracks = stemTracks(paths).filter((k) => k !== "vocals");
  const [restoredUrl, baselineUrl, vocalsUrl, crowdUrl, ...trackUrls] = await Promise.all([
    sign(paths.mr_restored_mp3),
    sign(paths.mr_baseline_mp3),
    paths.vocals_mp3 ? sign(paths.vocals_mp3) : null,
    paths.crowd_mp3 ? sign(paths.crowd_mp3) : null, // 관객 소리 지우기를 고른 작업만(12-14)
    ...tracks.map((k) => sign(paths[`${k}_mp3`])),
  ]);
  // 트랙 주소 하나라도 못 만들면 믹서 대신 A/B(복구 MR 기준)로 보여 준다
  const stemUrls =
    tracks.length && trackUrls.every(Boolean)
      ? tracks.map((k, i) => ({ track: k, url: trackUrls[i] as string }))
      : null;
  const downloads = await Promise.all(
    resultDownloads(paths, lang).map(async (d) => ({
      ...d,
      url: await sign(paths[d.key], downloadName(job.original_name, d.key, t)),
    })),
  );
  // 키 조절: 이미 만든 키·진행 중 요청. 조회가 실패해도 결과 화면은 그대로 보인다.
  const { data: keyRows } = await supabase
    .from("key_requests")
    .select("semitones, status, output_path, created_at")
    .eq("job_id", job.id);
  const keyInitial = Object.fromEntries((keyRows ?? []).map((r) => [r.semitones as number, r as KeyRow]));
  // 피아노 악보: 악보 작업(12-26)과 12-23~26의 Sound 작업. 주소를 못 만들면 그 쪽만 빠진다
  const scoreReport = report as unknown as ScoreReport;
  const isScore = job.tool === "score";
  const rawState = scoreState(paths, scoreReport);
  const sState = isScore && rawState === "none" ? "failed" : rawState; // 악보 작업인데 악보가 없으면 알린다
  const dState = scoreState(paths, scoreReport, "drums"); // 드럼 악보(12-27): 그 전 작업엔 없으니 none이면 숨긴다
  const buildView = async (kind: ScoreKind): Promise<ScoreView> => {
    const mp3Key = kind === "drums" ? "score_drums_mp3" : "score_mp3";
    const [mp3Url, ...pageUrls] = await Promise.all([
      paths[mp3Key] ? sign(paths[mp3Key]) : null,
      ...scorePages(paths, kind).map((p) => sign(p)),
    ]);
    return {
      info: kind === "drums" ? scoreReport.score_drums : scoreReport.score,
      mp3Url,
      pageUrls: pageUrls.filter((u): u is string => !!u),
      downloads: await Promise.all(
        scoreDownloads(paths, lang, kind).map(async (d) => ({ ...d, url: await sign(paths[d.key], scoreFileName(job.original_name, d.key, lang)) })),
      ),
    };
  };
  const [scoreView, drumView] = await Promise.all([
    sState === "ready" ? buildView("piano") : null,
    dState === "ready" ? buildView("drums") : null,
  ]);
  const hoursLeft = Math.max(1, Math.ceil((new Date(job.expires_at).getTime() - now.getTime()) / 3_600_000));
  const zones = choirZones(report);
  const marks = residualMarks(report);

  return (
    <>
      <div className="flex flex-col gap-2">
        <span className="font-mono text-xs tracking-[0.14em] text-accent">{fill(t.doneBadge, { h: hoursLeft })}</span>
        <h1 className="m-0 text-3xl font-extrabold tracking-tight break-words sm:text-[40px]">{title}</h1>
      </div>

      {isScore && <ScoreSection state={sState} view={scoreView} lang={lang} />}
      {isScore && <ScoreSection state={dState} view={drumView} lang={lang} kind="drums" />}

      {restoredUrl && baselineUrl ? (
        <ABPlayer
          jobId={job.id}
          restoredUrl={restoredUrl}
          baselineUrl={baselineUrl}
          vocalsUrl={vocalsUrl}
          crowdUrl={crowdUrl}
          stemUrls={stemUrls}
          zones={zones}
          marks={marks}
          durationS={report.duration_s}
          lang={lang}
        />
      ) : (
        <p className="text-text-sub">{t.playerFailed}</p>
      )}

      <p className="text-sm leading-relaxed text-text-sub">
        {t.explain}
      </p>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label={t.choirZones} value={fill(t.places, { n: zones.length })} />
        <Stat label={t.residual} value={fill(t.places, { n: marks.length })} />
        <Stat label={t.procTime} value={fill(t.minutes, { n: processingMinutes(report) })} />
      </section>

      <section className="flex flex-col gap-4">
        <h2 className="m-0 text-[22px] font-bold">{t.download}</h2>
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
          <p className="text-sm text-text-sub">{t.losslessOmitted}</p>
        )}
      </section>

      {!isScore && <ScoreSection state={sState} view={scoreView} lang={lang} />}
      {job.tool === "stem" && sState === "none" && (
        <p className="m-0 text-sm text-text-sub">
          {t.toScore}{" "}
          <Link href="/app?tool=score" className="font-semibold text-accent">
            {t.toScoreLink}
          </Link>
        </p>
      )}

      <KeyChange jobId={job.id} originalName={job.original_name} ttl={ttl} initial={keyInitial} lang={lang} />

      {lang === "ko" && (
        <section className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-6">
          <p className="m-0 text-sm text-text-sub">
            <b className="text-text">도움이 되셨나요?</b> 지금은 Beta 기간이라 무료예요. 커피 한 잔 후원은 엔진을 더 좋게 만드는 데 쓰여요.
          </p>
          <a href={KAKAOPAY_URL} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-12 items-center rounded-full border border-text px-6 font-semibold text-text no-underline">
            카카오페이로 후원하기
          </a>
        </section>
      )}
    </>
  );
}

function downloadClass(key: string, primary: boolean): string {
  const base = "inline-flex min-h-[52px] items-center gap-2.5 rounded-full px-[26px] no-underline";
  if (primary) return `${base} bg-accent font-bold text-on-accent`;
  if (key !== "mr_restored_wav" && key !== "mr_restored_flac" && key !== "mr_restored_mp3") return `${base} border border-line text-text-sub`;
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
