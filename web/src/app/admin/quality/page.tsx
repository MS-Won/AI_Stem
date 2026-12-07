import { Suspense } from "react";
import Link from "next/link";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { SiteHeader } from "@/components/SiteHeader";
import { aggregate, MIN_SAMPLE, parseDays, worst, type AnalysisRow, type Group } from "@/lib/quality-stats";

const fmt = (v: number | null, digits: number, suffix = "") => (v === null ? "-" : `${v.toFixed(digits)}${suffix}`);
const pct = (v: number | null) => (v === null ? "-" : `${(v * 100).toFixed(1)}%`);

/** 품질 분석 1단계: 입력 품질 × 합창 유무 표. 분석 행은 사용자·작업과 끊겨 있어 피드백과 짝짓지 않는다. */
export default function QualityPage({ searchParams }: PageProps<"/admin/quality">) {
  return (
    <>
      <SiteHeader lang="ko">
        <span className="text-text-sub">품질 분석</span>
      </SiteHeader>
      <main className="mx-auto flex w-full max-w-[1280px] flex-1 flex-col gap-8 px-4 pt-10 pb-20 sm:px-8">
        <Suspense fallback={<p className="text-text-sub">불러오는 중…</p>}>
          <Body searchParams={searchParams} />
        </Suspense>
      </main>
    </>
  );
}

async function Body({ searchParams }: Pick<PageProps<"/admin/quality">, "searchParams">) {
  const sp = await searchParams;
  const days = parseDays(typeof sp.days === "string" ? sp.days : undefined);
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) notFound();
  const { data, error } = await supabase.rpc("admin_quality", { p_days: days });
  if (error) notFound();
  const rows = (data ?? []) as AnalysisRow[];
  const groups = aggregate(rows);
  const bad = worst(groups);

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight">품질 분석</h1>
        <nav className="flex gap-3 text-sm">
          {[
            ["7", "7일"],
            ["30", "30일"],
            ["all", "전체"],
          ].map(([v, label]) => {
            const on = (v === "all" ? null : Number(v)) === days;
            return (
              <Link key={v} href={`/admin/quality?days=${v}`} className={on ? "font-bold text-text" : "text-text-sub"}>
                {label}
              </Link>
            );
          })}
          <Link href="/admin" className="text-text-sub">
            이용 현황
          </Link>
        </nav>
      </div>
      {rows.length < MIN_SAMPLE && (
        <p className="m-0 rounded-xl border border-line px-4 py-3 text-sm text-accent">
          표본이 {rows.length}곡이라 결론을 보류합니다({MIN_SAMPLE}곡 이상부터 비교).
        </p>
      )}
      <GroupTable title={`입력 품질 × 합창 (${rows.length}곡)`} groups={groups} />
      <GroupTable title="보컬 구간 꺼짐이 큰 조합 5개" groups={bad} />
      <p className="text-xs text-ink-dimmer">
        분석 기록에는 사용자·작업 번호·파일 이름이 없습니다(날짜만). 그래서 피드백(좋아요/아쉬워요)과는 짝짓지 않습니다. 꺼짐 = 보컬 구간
        MR이 앞뒤 반주보다 작아진 정도, A1 = MR이 원곡보다 큰 칸 비율.
      </p>
    </>
  );
}

function GroupTable({ title, groups }: { title: string; groups: Group[] }) {
  return (
    <section className="flex flex-col gap-3">
      <h2 className="m-0 text-lg font-bold">{title}</h2>
      <div className="overflow-x-auto rounded-2xl border border-line">
        <table className="w-full min-w-[720px] border-collapse text-left text-sm">
          <thead className="bg-surface text-ink-dimmer">
            <tr>
              {["입력 품질", "합창", "곡 수", "꺼짐(dB)", "남은 보컬", "A1 위반", "입력 음량(LUFS)", "분석 실패"].map((h) => (
                <th key={h} className="px-3 py-2 font-medium whitespace-nowrap">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {groups.length === 0 && (
              <tr>
                <td colSpan={8} className="px-3 py-4 text-text-sub">
                  아직 기록이 없습니다.
                </td>
              </tr>
            )}
            {groups.map((g) => (
              <tr key={`${g.input}|${g.choir}`} className="border-t border-line">
                <td className="px-3 py-2 whitespace-nowrap">{g.input}</td>
                <td className="px-3 py-2 whitespace-nowrap">{g.choir}</td>
                <td className="px-3 py-2 font-mono">{g.count}</td>
                <td className="px-3 py-2 font-mono">{fmt(g.hollow, 1)}</td>
                <td className="px-3 py-2 font-mono">{pct(g.leftover)}</td>
                <td className="px-3 py-2 font-mono">{pct(g.a1)}</td>
                <td className="px-3 py-2 font-mono">{fmt(g.lufs, 1)}</td>
                <td className="px-3 py-2 font-mono">{g.errors}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
