import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { ProStatus } from "./pro-status";

export const metadata: Metadata = { title: "축가 관리", robots: { index: false, follow: false } };

type Day = { day: string; visitors: number; views: number; renders: number; admin_views: number; dev_views: number };
type Job = {
  id: string;
  created_at: string;
  status: string;
  original_name: string;
  duration_s: number | null;
  error: string | null;
  internal: "admin" | "dev" | null;
  settings: { key?: number; tempo?: number; fadeIn?: number; fadeOut?: number; guideDb?: number; keep?: [number, number][] } | null;
  renders: number;
  last_render_status: string | null;
  last_render_key: number | null;
  pro_requests: number;
};
const STATUS: Record<string, string> = { queued: "대기", processing: "보컬 제거 중", done: "완료", failed: "실패", canceled: "취소" };
const WHO: Record<string, string> = { admin: "대표", dev: "기획실 테스트" };
const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
function settingsText(st: Job["settings"]): string {
  if (!st) return "설정 전";
  const parts: string[] = [];
  parts.push(st.key ? `키 ${st.key > 0 ? "+" : "−"}${Math.abs(st.key)}` : "원래 키");
  if (st.tempo) parts.push(`빠르기 ${st.tempo > 0 ? "+" : ""}${st.tempo}%`);
  if (st.keep?.length) {
    const kept = st.keep.reduce((t, [a, b]) => t + b - a, 0);
    parts.push(`남긴 길이 ${mmss(kept)}${st.keep.length > 1 ? ` (${st.keep.length - 1}곳 뺌)` : ""}`);
  }
  if (st.fadeIn) parts.push(`페이드 인 ${st.fadeIn}초`);
  if (st.fadeOut) parts.push(`페이드 아웃 ${st.fadeOut}초`);
  if (st.guideDb !== undefined && st.guideDb !== -12) parts.push(`연습용 보컬 ${st.guideDb}dB`);
  return parts.join(" · ");
}
type Pro = {
  id: number;
  created_at: string;
  job_id: string;
  original_name: string;
  body: string;
  contact: string;
  wedding_date: string | null;
  settings: { key?: number; tempo?: number } | null;
  status: "new" | "done";
};

type Fb = { id: number; created_at: string; job_id: string; original_name: string; body: string; internal: string | null };


const kst = (iso: string) =>
  new Date(iso).toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });

/** 대표용 축가 관리: 방문자 기록과 Pro 요청. admins 표에 있는 사람만, 아니면 404. */
export default function WeddingAdminPage() {
  return (
    <main className="wrap" style={{ padding: "40px 20px 80px", maxWidth: 1000, margin: "0 auto" }}>
      <h1 style={{ fontSize: 28 }}>축가 관리</h1>
      <Suspense fallback={<p className="muted">불러오는 중…</p>}>
        <Body />
      </Suspense>
    </main>
  );
}

async function Body() {
  await connection();
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) notFound();
  const [v, p, jb, fb] = await Promise.all([
    supabase.rpc("admin_wedding_visits", { p_days: 30 }),
    supabase.rpc("admin_pro_requests"),
    supabase.rpc("admin_wedding_jobs", { p_limit: 100 }),
    supabase.rpc("admin_wedding_feedback"),
  ]);
  const fbs = (fb.data ?? []) as Fb[];
  if (v.error && p.error) notFound();
  const jobs = (jb.data ?? []) as Job[];
  const guestJobs = jobs.filter((j) => !j.internal).length;
  const days = (v.data ?? []) as Day[];
  const pros = (p.data ?? []) as Pro[];
  const sum = (k: keyof Day, n: number) => days.slice(0, n).reduce((t, d) => t + Number(d[k]), 0);
  const open = pros.filter((r) => r.status === "new").length;

  return (
    <>
      <section className="card" style={{ marginTop: 20 }}>
        <h2 style={{ fontSize: 20 }}>방문자 (/wedding 화면)</h2>
        <p>
          오늘 <b>{sum("visitors", 1)}</b>명 · 최근 7일 <b>{sum("visitors", 7)}</b>명 · 30일 <b>{sum("visitors", 30)}</b>명
          <span className="muted"> · 30일 페이지뷰 {sum("views", 30)} · 30일 완성본 {sum("renders", 30)}개</span>
        </p>
        <p className="muted" style={{ fontSize: 13 }}>
          내부 방문(손님 숫자에서 뺌) 30일: 대표 {sum("admin_views", 30)}회 · 기획실 테스트 {sum("dev_views", 30)}회
        </p>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
          <thead>
            <tr style={{ textAlign: "left" }}>
              <th>날짜</th>
              <th>방문자</th>
              <th>페이지뷰</th>
              <th>완성본</th>
              <th>대표</th>
              <th>테스트</th>
            </tr>
          </thead>
          <tbody>
            {days.slice(0, 14).map((d) => (
              <tr key={d.day} style={{ borderTop: "1px solid #eee" }}>
                <td>{d.day.slice(5)}</td>
                <td>{d.visitors}</td>
                <td>{d.views}</td>
                <td>{d.renders}</td>
                <td className="muted">{d.admin_views}</td>
                <td className="muted">{d.dev_views}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted" style={{ fontSize: 13 }}>
          방문자·페이지뷰·완성본은 손님만 셉니다(같은 브라우저는 하루 1명). 대표 = 관리 화면을 연 브라우저, 테스트 = 기획실이 localhost에서 연 화면(페이지뷰).
        </p>
      </section>

      <section className="card" style={{ marginTop: 20 }}>
        <h2 style={{ fontSize: 20 }}>
          축가 작업 <span className="muted">· 손님 {guestJobs}건 / 전체 {jobs.length}건</span>
        </h2>
        {jb.error && <p className="muted">작업 목록을 불러오지 못했어요.</p>}
        {jobs.map((j) => (
          <div key={j.id} style={{ borderTop: "1px solid #eee", padding: "10px 0", opacity: j.internal ? 0.55 : 1 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
              <b style={{ wordBreak: "break-all" }}>
                {j.original_name}
                {j.internal && <span className="tier" style={{ marginLeft: 6 }}>{WHO[j.internal]}</span>}
              </b>
              <span className="muted">
                {kst(j.created_at)} · {STATUS[j.status] ?? j.status}
                {j.duration_s ? ` · 원곡 ${mmss(Number(j.duration_s))}` : ""}
              </span>
            </div>
            <div className="muted" style={{ marginTop: 4 }}>
              {settingsText(j.settings)} · 완성본 {j.renders}번
              {j.last_render_status ? `(마지막: ${STATUS[j.last_render_status] ?? j.last_render_status}${j.last_render_key ? `, 키 ${j.last_render_key}` : ""})` : ""}
              {j.pro_requests ? ` · Pro 요청 ${j.pro_requests}건` : ""}
              {j.error ? ` · 오류: ${j.error}` : ""}
            </div>
          </div>
        ))}
      </section>

      <section className="card" style={{ marginTop: 20 }}>
        <h2 style={{ fontSize: 20 }}>
          Pro 요청 <span className="muted">· 처리 전 {open}건</span>
        </h2>
        {pros.length === 0 && <p className="muted">아직 요청이 없어요.</p>}
        {pros.map((r) => (
          <div key={r.id} style={{ borderTop: "1px solid #eee", padding: "12px 0", opacity: r.status === "done" ? 0.55 : 1 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
              <b style={{ wordBreak: "break-all" }}>{r.original_name}</b>
              <span className="muted">
                {kst(r.created_at)} · 키 {r.settings?.key ?? 0} · 빠르기 {r.settings?.tempo ?? 0}%
              </span>
            </div>
            <p style={{ whiteSpace: "pre-wrap", margin: "6px 0" }}>{r.body}</p>
            <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
              <a href={`mailto:${r.contact}?subject=${encodeURIComponent("[Ladida Wedding] Pro 편집 요청 답장 - " + r.original_name)}`}>{r.contact}</a>
              <span className="muted" style={{ fontSize: 12 }}>작업 {r.job_id.slice(0, 8)}</span>
              <ProStatus id={r.id} status={r.status} />
            </div>
          </div>
        ))}
      </section>

      <section className="card" style={{ marginTop: 20 }}>
        <h2 style={{ fontSize: 20 }}>
          개발자에게 한 마디 <span className="muted">· {fbs.filter((f) => !f.internal).length}건</span>
        </h2>
        {fbs.length === 0 && <p className="muted">아직 의견이 없어요.</p>}
        {fbs.map((f) => (
          <div key={f.id} style={{ borderTop: "1px solid #eee", padding: "12px 0", opacity: f.internal ? 0.55 : 1 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
              <b style={{ wordBreak: "break-all" }}>{f.original_name}</b>
              <span className="muted">
                {kst(f.created_at)}
                {f.internal ? ` · ${f.internal === "admin" ? "대표" : "기획실 테스트"}` : ""} · 작업 {f.job_id.slice(0, 8)}
              </span>
            </div>
            <p style={{ whiteSpace: "pre-wrap", margin: "6px 0 0" }}>{f.body}</p>
          </div>
        ))}
      </section>
    </>
  );
}
