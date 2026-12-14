import { Suspense } from "react";
import Link from "next/link";
import { connection } from "next/server";
import type { Metadata } from "next";
import { createClient } from "@/lib/supabase/server";
import { AnonStart } from "../../app/anon-start";
import { MakeShell } from "./shell";
import { WeddingUpload } from "./upload";

export const metadata: Metadata = { title: "축가 MR 만들기 · Ladida Wedding", robots: { index: false, follow: false } };

export default function WeddingMakePage() {
  return (
    <MakeShell step={1}>
      <Suspense fallback={<p className="muted">불러오는 중…</p>}>
        <Body />
      </Suspense>
    </MakeShell>
  );
}

const STATUS: Record<string, string> = { queued: "차례를 기다리는 중", processing: "보컬을 제거하는 중", done: "MR 조정하기", failed: "실패", canceled: "취소됨" };

async function Body() {
  await connection();
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) return <AnonStart lang="ko" />;
  const { data: jobs } = await supabase
    .from("jobs")
    .select("id, status, original_name, files_deleted_at, created_at")
    .eq("tool", "wedding")
    .order("created_at", { ascending: false })
    .limit(10);
  const live = (jobs ?? []).filter((j) => !j.files_deleted_at);
  return (
    <>
      <WeddingUpload userId={auth.user.id} />
      {live.length > 0 && (
        <>
          <div className="state-tag">내 축가 작업</div>
          <ul className="files" style={{ background: "#fff" }}>
            {live.map((j) => (
              <li key={j.id}>
                <div className="name">
                  <b>{j.original_name}</b>
                  <span>{STATUS[j.status] ?? j.status}</span>
                </div>
                <div className="get">
                  <Link className="btn" href={`/wedding/make/${j.id}`}>
                    열기
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}
