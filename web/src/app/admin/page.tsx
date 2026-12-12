import { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { externalLine, sourceLabel, type ExternalStats } from "@/lib/first-touch";
import { visitorLine, kstDay, type VisitStats } from "@/lib/visit";
import type { DailyRow } from "@/lib/traffic";
import { TrafficChart } from "./traffic-chart";

type SourceRow = { source: string; new_7d: number; active_7d: number; jobs_7d: number; users_all: number; jobs_all: number };

type PathRow = { path: string; visitors_7d: number; views_7d: number };

type Row = {
  id: string;
  created_at: string;
  status: string;
  original_name: string;
  is_anonymous: boolean;
  email: string | null;
  user_id: string;
  duration_s: number | null;
  process_s: number | null;
  choir: number | null;
  residual: number | null;
  error: string | null;
  feedback: { rating: "good" | "bad"; comment: string; marks: number[]; at: string }[] | null;
  tool?: string;
  key_changes?: number;
};

const TOOL: Record<string, string> = { mr: "MR 분리", stem: "악기 분리" };

const STATUS: Record<string, string> = { queued: "대기", processing: "처리 중", done: "완료", failed: "실패", canceled: "취소" };

function kst(iso: string): string {
  return new Date(iso).toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function mmss(s: number): string {
  const t = Math.round(s);
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
}

/** 대표용 이용 현황. admins 표에 있는 사람만 볼 수 있고, 아니면 404. */
export default function AdminPage() {
  return (
    <>
      <SiteHeader lang="ko">
        <span className="text-text-sub">이용 현황</span>
      </SiteHeader>
      <main className="mx-auto flex w-full max-w-[1280px] flex-1 flex-col gap-8 px-4 pt-10 pb-20 sm:px-8">
        <Suspense fallback={<p className="text-text-sub">불러오는 중…</p>}>
          <Overview />
        </Suspense>
      </main>
    </>
  );
}

async function Overview() {
  await connection(); // 요청 때만 렌더링(미리 렌더링 중 Supabase 세션 확인·현재 시각이 Date.now()를 불러 콘솔 오류)
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) notFound();
  const { data, error } = await supabase.rpc("admin_jobs", { p_limit: 500 });
  if (error) notFound();
  const rows = (data ?? []) as Row[];

  const todayKst = new Date().toLocaleDateString("ko-KR", { timeZone: "Asia/Seoul" });
  const today = rows.filter((r) => new Date(r.created_at).toLocaleDateString("ko-KR", { timeZone: "Asia/Seoul" }) === todayKst);
  const users = new Set(rows.map((r) => r.user_id)).size;
  const failed = rows.filter((r) => r.status === "failed").length;
  const bad = rows.filter((r) => r.feedback?.some((f) => f.rating === "bad")).length;
  // 저장소: 70%를 넘으면 워커가 Stem 업로드만 건너뛴다(대표 결정 2026-12-06). 확인 실패해도 화면은 보인다.
  const storage = await supabase.rpc("admin_storage");
  const st = (storage.data as { used_bytes: number; stems_skipped_7d: number }[] | null)?.[0];
  // MR 키 조절 요청 수(유료 기능 후보 판단용). 확인 실패해도 화면은 보인다.
  const keys = await supabase.rpc("admin_key_requests");
  const kr = (keys.data as { total_7d: number; done_7d: number; failed_7d: number }[] | null)?.[0];
  // 외부 사용자·유입 경로(2주 유입 스프린트 측정용). 확인 실패해도 화면은 보인다.
  const ext = await supabase.rpc("admin_external");
  const ex = ext.error ? null : ((ext.data as ExternalStats[] | null)?.[0] ?? null);
  const src = await supabase.rpc("admin_sources");
  const sources = src.error ? null : ((src.data ?? []) as SourceRow[]);
  // 방문자(하루 단위, 대표 브라우저·로봇 제외). 확인 실패해도 화면은 보인다.
  const vis = await supabase.rpc("admin_visits");
  const vs = vis.error ? null : ((vis.data as VisitStats[] | null)?.[0] ?? null);
  const vp = await supabase.rpc("admin_visit_paths");
  const paths = vp.error ? null : ((vp.data ?? []) as PathRow[]);
  // 유입 그래프(일별·경로별). 확인 실패해도 화면은 보인다.
  const dl = await supabase.rpc("admin_daily", { p_days: 365 });
  const daily = dl.error ? null : ((dl.data ?? []) as DailyRow[]);

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight">이용 현황</h1>
        <Link href="/admin/quality" className="text-sm text-text-sub">
          품질 분석
        </Link>
      </div>
      {daily ? <TrafficChart rows={daily} today={kstDay(new Date())} /> : <p className="m-0 text-sm text-text-sub">유입 그래프: 확인 못 함</p>}
      <p className="m-0 text-base font-semibold">{visitorLine(vs)}</p>
      <PathTable rows={paths} />
      <p className="m-0 text-xs text-ink-dimmer">
        방문자 = 같은 브라우저를 하루 1명으로 센 합(12-11부터). 관리 화면을 연 브라우저와 검색 로봇은 세지 않습니다. 경로 = 페이지별 방문자(그날 처음 들어온 페이지)·페이지뷰.
      </p>
      <p className="m-0 text-base font-semibold">{externalLine(ex)}</p>
      <SourceTable rows={sources} />
      <p className="m-0 text-xs text-ink-dimmer">
        유입 경로 = 첫 방문의 utm_source, 없으면 referrer 도메인. 새 사용자에는 작업 안 한 방문자가 섞이고, &apos;직접&apos;에는 12-08 이전 사용자도 들어갑니다.
      </p>
      <StorageLine used={storage.error || !st ? null : Number(st.used_bytes)} skipped={st?.stems_skipped_7d ?? 0} />
      <p className="m-0 text-sm text-text-sub">
        {keys.error || !kr ? "키 변환: 확인 못 함" : `최근 7일 키 변환 ${kr.total_7d}회 (완료 ${kr.done_7d} · 실패 ${kr.failed_7d})`}
      </p>
      <section className="grid grid-cols-2 gap-4 sm:grid-cols-5">
        <Stat label="오늘 작업" value={today.length} />
        <Stat label="전체 작업(최근 500)" value={rows.length} />
        <Stat label="사용자 수" value={users} />
        <Stat label="실패" value={failed} />
        <Stat label="아쉬움 피드백" value={bad} />
      </section>
      <div className="overflow-x-auto rounded-2xl border border-line">
        <table className="w-full min-w-[960px] border-collapse text-left text-sm">
          <thead className="bg-surface text-ink-dimmer">
            <tr>
              {["시각", "사용자", "작업", "파일", "상태", "길이", "처리", "합창/잔여", "피드백"].map((h) => (
                <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-t border-line align-top">
                <td className="px-3 py-2 font-mono whitespace-nowrap">{kst(r.created_at)}</td>
                <td className="px-3 py-2 whitespace-nowrap">
                  {r.is_anonymous ? `익명 ${r.user_id.slice(0, 6)}` : (r.email ?? r.user_id.slice(0, 6))}
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  <span className={r.tool === "stem" ? "font-semibold text-accent" : ""}>{TOOL[r.tool ?? "mr"] ?? r.tool}</span>
                  {(r.key_changes ?? 0) > 0 && <span className="block text-xs text-text-sub">키 변환 {r.key_changes}회</span>}
                </td>
                <td className="max-w-[260px] truncate px-3 py-2 whitespace-nowrap" title={r.original_name}>
                  {r.original_name}
                </td>
                <td className="px-3 py-2 whitespace-nowrap">
                  {STATUS[r.status] ?? r.status}
                  {r.error && (
                    <span className="block max-w-[200px] truncate text-xs text-accent" title={r.error}>
                      {r.error}
                    </span>
                  )}
                </td>
                <td className="px-3 py-2 font-mono whitespace-nowrap">{r.duration_s ? mmss(r.duration_s) : "-"}</td>
                <td className="px-3 py-2 font-mono whitespace-nowrap">{r.process_s ? mmss(r.process_s) : "-"}</td>
                <td className="px-3 py-2 font-mono whitespace-nowrap">{r.choir != null ? `${r.choir}/${r.residual ?? 0}` : "-"}</td>
                <td className="min-w-[280px] px-3 py-2">
                  {(r.feedback ?? []).map((f, i) => (
                    <div key={i} className="mb-1">
                      <span className={f.rating === "bad" ? "text-accent" : "text-text"}>{f.rating === "bad" ? "아쉬움" : "좋음"}</span>
                      {f.comment && <span className="text-text-sub"> · {f.comment}</span>}
                      {f.marks?.length > 0 && (
                        <span className="font-mono text-xs text-ink-dimmer"> · {f.marks.map((m) => mmss(Number(m))).join(", ")}</span>
                      )}
                    </div>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-ink-dimmer">음원은 24시간 뒤 삭제되고, 처리 기록과 피드백만 남습니다.</p>
    </>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex flex-col gap-1 border-t border-text pt-4">
      <span className="text-sm text-ink-dimmer">{label}</span>
      <span className="text-3xl font-extrabold">{value}</span>
    </div>
  );
}

const STORAGE_LIMIT_MB = 1024; // Supabase 무료 요금제 전체 저장소(엔진 STORAGE_LIMIT_BYTES와 같게)

function StorageLine({ used, skipped }: { used: number | null; skipped: number }) {
  if (used == null) return <p className="m-0 text-sm text-text-sub">저장소 사용량: 확인 못 함</p>;
  const mb = Math.round(used / 1024 / 1024);
  const pct = Math.round((mb / STORAGE_LIMIT_MB) * 100);
  return (
    <p className={`m-0 text-sm ${pct >= 70 ? "font-semibold text-accent" : "text-text-sub"}`}>
      저장소 사용 {mb} MB / {STORAGE_LIMIT_MB} MB ({pct}%) · 최근 7일 Stem 건너뜀 {skipped}회
    </p>
  );
}

/** 유입 경로별 외부 사용자. 휴대폰에서는 가로로 밀어 본다(줄바꿈 없이). */
function SourceTable({ rows }: { rows: SourceRow[] | null }) {
  if (!rows) return <p className="m-0 text-sm text-text-sub">유입 경로: 확인 못 함</p>;
  const heads = ["유입 경로", "새 사용자 7일", "작업한 사람 7일", "작업 7일", "작업한 사람 전체", "작업 전체"];
  return (
    <div className="overflow-x-auto rounded-2xl border border-line">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-surface text-ink-dimmer">
          <tr>
            {heads.map((h) => (
              <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.source} className="border-t border-line">
              <td className="max-w-[200px] truncate px-3 py-2 whitespace-nowrap" title={r.source}>
                {sourceLabel(r.source)}
              </td>
              {[r.new_7d, r.active_7d, r.jobs_7d, r.users_all, r.jobs_all].map((n, i) => (
                <td key={i} className="px-3 py-2 font-mono whitespace-nowrap">
                  {n}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** 최근 7일 페이지별 방문자·페이지뷰(상위 30). */
function PathTable({ rows }: { rows: PathRow[] | null }) {
  if (!rows) return <p className="m-0 text-sm text-text-sub">페이지별 방문: 확인 못 함</p>;
  if (rows.length === 0) return <p className="m-0 text-sm text-text-sub">페이지별 방문: 아직 기록 없음</p>;
  return (
    <div className="overflow-x-auto rounded-2xl border border-line">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-surface text-ink-dimmer">
          <tr>
            {["페이지", "방문자 7일", "페이지뷰 7일"].map((h) => (
              <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.path} className="border-t border-line">
              <td className="max-w-[260px] truncate px-3 py-2 font-mono whitespace-nowrap" title={r.path}>
                {r.path}
              </td>
              <td className="px-3 py-2 font-mono whitespace-nowrap">{r.visitors_7d}</td>
              <td className="px-3 py-2 font-mono whitespace-nowrap">{r.views_7d}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
