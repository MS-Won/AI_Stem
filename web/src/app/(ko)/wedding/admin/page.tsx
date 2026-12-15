import { Suspense } from "react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { ProStatus } from "./pro-status";

export const metadata: Metadata = { title: "축가 관리", robots: { index: false, follow: false } };

type Day = { day: string; visitors: number; views: number; renders: number };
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
  const [v, p] = await Promise.all([supabase.rpc("admin_wedding_visits", { p_days: 30 }), supabase.rpc("admin_pro_requests")]);
  if (v.error && p.error) notFound();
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
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
          <thead>
            <tr style={{ textAlign: "left" }}>
              <th>날짜</th>
              <th>방문자</th>
              <th>페이지뷰</th>
              <th>완성본</th>
            </tr>
          </thead>
          <tbody>
            {days.slice(0, 14).map((d) => (
              <tr key={d.day} style={{ borderTop: "1px solid #eee" }}>
                <td>{d.day.slice(5)}</td>
                <td>{d.visitors}</td>
                <td>{d.views}</td>
                <td>{d.renders}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted" style={{ fontSize: 13 }}>방문자는 하루 기준(같은 브라우저는 하루 1명). 관리자 브라우저는 세지 않아요.</p>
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
                {kst(r.created_at)} · 예식 {r.wedding_date ?? "미정"} · 키 {r.settings?.key ?? 0} · 빠르기 {r.settings?.tempo ?? 0}%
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
    </>
  );
}
