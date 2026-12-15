import { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { sourceLabel } from "@/lib/first-touch";
import { kstDay } from "@/lib/visit";
import type { WeddingSettings } from "@/lib/wedding";
import { adminName as displayName, jobKind, remaining, statusText, toolLabel } from "@/lib/admin";
import type { DailyRow } from "@/lib/traffic";
import { TrafficChart } from "./traffic-chart";
import { RequestCheck } from "./request-check";

const STORAGE_LIMIT_MB = 1024;

type Service = "lab" | "wedding";
type Tab = Service | "feedback";
type View = "users" | "jobs";

type Overview = {
  lab_visitors_today: number; wedding_visitors_today: number; lab_jobs_today: number; wedding_jobs_today: number;
  lab_visitors_all: number; wedding_visitors_all: number; lab_jobs_all: number; wedding_jobs_all: number; unread_requests: number;
};
type SourceRow = { source: string; users_all: number; jobs_all: number };
type JobRow = {
  id: string; created_at: string; user_label: string; is_test: boolean; tool: string; status: string; original_name: string;
  files_deleted: boolean; error: string | null; settings: WeddingSettings | null; renders: number; pro_requests: number; key_changes: number;
};
type ProRow = { id: number; created_at: string; job_id: string; original_name: string; body: string; contact: string; status: "new" | "done"; expires_at: string; is_test: boolean };
type LabFb = { id: number; created_at: string; original_name: string; tool: string; rating: "good" | "bad"; comment: string; is_test: boolean };
type WedFb = { id: number; created_at: string; original_name: string; body: string; internal: string | null };

const kst = (iso: string) =>
  new Date(iso).toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });

/** 대표용 통합 관리 화면(Lab·Wedding). admins 표에 있는 사람만, 아니면 404. */
export default function AdminPage({ searchParams }: { searchParams: Promise<{ s?: string; v?: string }> }) {
  return (
    <>
      <SiteHeader lang="ko">
        <span className="text-text-sub">관리</span>
      </SiteHeader>
      <main className="mx-auto flex w-full max-w-[1280px] flex-1 flex-col gap-6 px-4 pt-10 pb-20 sm:px-8">
        <Suspense fallback={<p className="text-text-sub">불러오는 중…</p>}>
          <Body searchParams={searchParams} />
        </Suspense>
      </main>
    </>
  );
}

async function Body({ searchParams }: { searchParams: Promise<{ s?: string; v?: string }> }) {
  await connection();
  const sp = await searchParams;
  const tab: Tab = sp.s === "wedding" || sp.s === "feedback" ? sp.s : "lab";
  const view: View = sp.v === "jobs" ? "jobs" : "users";
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) notFound();
  const ov = await supabase.rpc("admin_overview");
  if (ov.error) notFound();
  const o = (ov.data as Overview[])[0];
  const st = await supabase.rpc("admin_storage");
  const used = st.error ? null : Number((st.data as { used_bytes: number }[] | null)?.[0]?.used_bytes ?? 0);

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight">관리</h1>
        <Link href="/admin/quality" className="text-sm text-text-sub">
          품질 분석
        </Link>
      </div>
      <StorageBar used={used} />
      {tab !== "feedback" && <OverviewTable o={o} />}
      <nav className="flex flex-wrap gap-2">
        {(
          [
            ["lab", "Ladida Lab"],
            ["wedding", "Ladida Wedding"],
            ["feedback", `Feedback${o.unread_requests ? ` (${o.unread_requests})` : ""}`],
          ] as const
        ).map(([k, label]) => (
          <Toggle key={k} href={`/admin?s=${k}`} on={tab === k} red={k === "feedback" && o.unread_requests > 0}>
            {label}
          </Toggle>
        ))}
      </nav>
      {tab === "feedback" ? (
        <FeedbackView />
      ) : (
        <>
          <nav className="flex gap-2">
            <Toggle href={`/admin?s=${tab}`} on={view === "users"} small>
              사용자통계
            </Toggle>
            <Toggle href={`/admin?s=${tab}&v=jobs`} on={view === "jobs"} small>
              작업통계
            </Toggle>
          </nav>
          {view === "users" ? <UsersView service={tab} /> : <JobsView service={tab} />}
        </>
      )}
    </>
  );
}

function Toggle({ href, on, small, red, children }: { href: string; on: boolean; small?: boolean; red?: boolean; children: React.ReactNode }) {
  const size = small ? "min-h-9 px-4 text-sm" : "min-h-11 px-5 text-base font-semibold";
  const tone = on ? "border-text bg-text text-bg" : red ? "border-red-500 text-red-500" : "border-line text-text-sub";
  return (
    <Link href={href} className={`inline-flex items-center rounded-full border no-underline ${size} ${tone}`}>
      {children}
    </Link>
  );
}

function StorageBar({ used }: { used: number | null }) {
  if (used == null) return <p className="m-0 text-sm text-text-sub">저장소 사용량: 확인 못 함</p>;
  const mb = Math.round(used / 1024 / 1024);
  const pct = Math.min(100, Math.round((mb / STORAGE_LIMIT_MB) * 100));
  const color = pct >= 70 ? "bg-red-500" : pct >= 50 ? "bg-amber-400" : "bg-accent";
  return (
    <section className="rounded-2xl border border-line p-4">
      <div className="mb-2 flex justify-between text-sm">
        <b>저장소 사용량</b>
        <span className={pct >= 70 ? "font-semibold text-red-500" : "text-text-sub"}>
          {mb} MB / {STORAGE_LIMIT_MB} MB ({pct}%)
        </span>
      </div>
      <div className="relative h-4 overflow-hidden rounded-full bg-surface" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
        <div className="absolute top-0 bottom-0 w-px bg-text-sub" style={{ left: "70%" }} title="70%: 악기 분리 업로드 건너뜀" />
      </div>
      <p className="m-0 mt-2 text-xs text-ink-dimmer">세로선(70%)을 넘으면 워커가 악기 분리 파일 업로드를 건너뜁니다.</p>
    </section>
  );
}

function OverviewTable({ o }: { o: Overview }) {
  const rows: [string, number, number, number][] = [
    ["오늘 방문자", o.lab_visitors_today + o.wedding_visitors_today, o.lab_visitors_today, o.wedding_visitors_today],
    ["오늘 작업량", o.lab_jobs_today + o.wedding_jobs_today, o.lab_jobs_today, o.wedding_jobs_today],
    ["누적 방문자", o.lab_visitors_all + o.wedding_visitors_all, o.lab_visitors_all, o.wedding_visitors_all],
    ["누적 작업량", o.lab_jobs_all + o.wedding_jobs_all, o.lab_jobs_all, o.wedding_jobs_all],
  ];
  return (
    <section className="overflow-x-auto rounded-2xl border border-line">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-surface text-ink-dimmer">
          <tr>
            {["전체 이용현황", "전체", "Lab", "Wedding"].map((h) => (
              <th key={h} className="px-4 py-2 font-medium whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, all, lab, wed]) => (
            <tr key={label} className="border-t border-line">
              <td className="px-4 py-2 whitespace-nowrap">{label}</td>
              <td className="px-4 py-2 font-mono text-base font-bold">{all}</td>
              <td className="px-4 py-2 font-mono">{lab}</td>
              <td className="px-4 py-2 font-mono">{wed}</td>
            </tr>
          ))}
          <tr className="border-t border-line">
            <td className="px-4 py-2 whitespace-nowrap">읽지 않은 요청사항</td>
            <td colSpan={3} className={`px-4 py-2 font-mono text-base font-bold ${o.unread_requests > 0 ? "text-red-500" : ""}`}>
              {o.unread_requests > 0 ? <Link href="/admin?s=feedback" className="text-red-500">{o.unread_requests}개</Link> : "0개"}
            </td>
          </tr>
        </tbody>
      </table>
      <p className="m-0 px-4 py-2 text-xs text-ink-dimmer">
        방문자 = 같은 브라우저를 하루 1명으로 센 합(로봇·관리 화면을 연 브라우저 제외). 작업량 = 올린 곡 수(테스트 계정 제외).
      </p>
    </section>
  );
}

async function UsersView({ service }: { service: Service }) {
  const supabase = await createClient();
  const [d, s] = await Promise.all([
    supabase.rpc("admin_service_daily", { p_service: service, p_days: 365 }),
    supabase.rpc("admin_service_sources", { p_service: service }),
  ]);
  const daily = d.error ? null : ((d.data ?? []) as DailyRow[]);
  const sources = s.error ? null : ((s.data ?? []) as SourceRow[]);
  return (
    <>
      {daily ? <TrafficChart rows={daily} today={kstDay(new Date())} /> : <p className="m-0 text-sm text-text-sub">이용현황 그래프: 확인 못 함</p>}
      {sources ? (
        <div className="max-w-[520px] overflow-x-auto rounded-2xl border border-line">
          <table className="w-full border-collapse text-left text-sm">
            <thead className="bg-surface text-ink-dimmer">
              <tr>
                {["유입 경로", "누적 사용자", "누적 작업량"].map((h) => (
                  <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sources.map((r) => (
                <tr key={r.source} className="border-t border-line">
                  <td className="px-3 py-2 whitespace-nowrap">{sourceLabel(r.source)}</td>
                  <td className="px-3 py-2 font-mono">{r.users_all}</td>
                  <td className="px-3 py-2 font-mono">{r.jobs_all}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="m-0 text-sm text-text-sub">유입 경로: 확인 못 함</p>
      )}
    </>
  );
}

async function JobsView({ service }: { service: Service }) {
  const supabase = await createClient();
  const { data, error } = await supabase.rpc("admin_service_jobs", { p_service: service, p_limit: 300 });
  if (error) return <p className="m-0 text-sm text-text-sub">작업 목록: 확인 못 함</p>;
  const rows = (data ?? []) as JobRow[];
  return (
    <div className="overflow-x-auto rounded-2xl border border-line">
      <table className="w-full min-w-[760px] border-collapse text-left text-sm">
        <thead className="bg-surface text-ink-dimmer">
          <tr>
            {["일시", "사용자", "작업목록", "파일이름", "상태"].map((h) => (
              <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className={`border-t border-line align-top ${r.is_test ? "text-text-sub" : ""}`}>
              <td className="px-3 py-2 font-mono whitespace-nowrap">{kst(r.created_at)}</td>
              <td className="max-w-[220px] truncate px-3 py-2 whitespace-nowrap" title={r.user_label}>
                {r.user_label}
              </td>
              <td className="px-3 py-2 whitespace-nowrap">{jobKind(r)}</td>
              <td className="max-w-[320px] truncate px-3 py-2 whitespace-nowrap" title={displayName(r.original_name)}>
                {displayName(r.original_name)}
              </td>
              <td className="px-3 py-2 whitespace-nowrap">
                {statusText(r.status, r.files_deleted)}
                {r.error && (
                  <span className="block max-w-[220px] truncate text-xs text-red-500" title={r.error}>
                    {r.error}
                  </span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

async function FeedbackView() {
  const supabase = await createClient();
  const [p, lf, wf] = await Promise.all([
    supabase.rpc("admin_pro_requests"),
    supabase.rpc("admin_lab_feedback"),
    supabase.rpc("admin_wedding_feedback"),
  ]);
  const pros = (p.data ?? []) as ProRow[];
  const labs = (lf.data ?? []) as LabFb[];
  const weds = (wf.data ?? []) as WedFb[];
  const now = new Date().getTime();
  return (
    <>
      <section className="flex flex-col gap-3">
        <h2 className="m-0 text-xl font-bold">
          a. 요청사항 <span className="text-sm font-normal text-text-sub">Wedding Pro 편집 요청 · 체크하면 완료</span>
        </h2>
        {p.error ? (
          <p className="m-0 text-sm text-text-sub">확인 못 함</p>
        ) : pros.length === 0 ? (
          <p className="m-0 text-sm text-text-sub">아직 없습니다.</p>
        ) : (
          pros.map((r) => (
            <div
              key={r.id}
              className={`flex gap-3 rounded-2xl border p-4 ${r.status === "done" ? "border-line opacity-50" : "border-red-400"}`}
            >
              <RequestCheck id={r.id} done={r.status === "done"} />
              <div className="flex min-w-0 flex-1 flex-col gap-1">
                <div className="flex flex-wrap gap-x-3 text-sm">
                  <b>{displayName(r.original_name)}</b>
                  <span className="text-text-sub">{kst(r.created_at)}</span>
                  {r.is_test && <span className="text-text-sub">(test)</span>}
                  <span className={r.status === "new" ? "font-semibold text-red-500" : "text-text-sub"}>남은 기한: {remaining(r.expires_at, now)}</span>
                </div>
                <p className="m-0 text-sm whitespace-pre-wrap">{r.body}</p>
                <a className="text-sm" href={`mailto:${r.contact}?subject=${encodeURIComponent(`[Ladida Wedding] ${displayName(r.original_name)} Pro 편집 요청`)}`}>
                  {r.contact}
                </a>
              </div>
            </div>
          ))
        )}
        <p className="m-0 text-xs text-ink-dimmer">남은 기한 = 그 곡의 파일이 지워지기까지 남은 시간. 지나면 원본이 없어 편집할 수 없습니다.</p>
      </section>
      <section className="flex flex-col gap-3">
        <h2 className="m-0 text-xl font-bold">b. 피드백</h2>
        <h3 className="m-0 text-base">Ladida Lab</h3>
        {labs.length === 0 ? (
          <p className="m-0 text-sm text-text-sub">아직 없습니다.</p>
        ) : (
          labs.map((f) => (
            <div key={f.id} className={`rounded-xl border border-line p-3 text-sm ${f.is_test ? "opacity-50" : ""}`}>
              <span className={f.rating === "bad" ? "font-semibold text-red-500" : ""}>{f.rating === "bad" ? "아쉬움" : "좋음"}</span>
              <span className="text-text-sub">
                {" "}
                · {kst(f.created_at)} · {toolLabel(f.tool)} · {displayName(f.original_name)}
                {f.is_test ? " (test)" : ""}
              </span>
              {f.comment && <p className="m-0 mt-1 whitespace-pre-wrap">{f.comment}</p>}
            </div>
          ))
        )}
        <h3 className="m-0 mt-2 text-base">Ladida Wedding</h3>
        {weds.length === 0 ? (
          <p className="m-0 text-sm text-text-sub">아직 없습니다.</p>
        ) : (
          weds.map((f) => (
            <div key={f.id} className={`rounded-xl border border-line p-3 text-sm ${f.internal ? "opacity-50" : ""}`}>
              <span className="text-text-sub">
                {kst(f.created_at)} · {displayName(f.original_name)}
                {f.internal ? " (test)" : ""}
              </span>
              <p className="m-0 mt-1 whitespace-pre-wrap">{f.body}</p>
            </div>
          ))
        )}
      </section>
    </>
  );
}
