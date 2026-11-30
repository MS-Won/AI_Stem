import { Suspense } from "react";
import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { SignOutButton } from "./sign-out-button";
import { UploadForm } from "./upload-form";
import { JobList, type JobRow } from "./job-list";

export default function AppPage() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-8 px-4 py-10">
      <header className="flex items-center justify-between">
        <p className="font-mono text-sm text-text-sub">MS Audio</p>
        <SignOutButton />
      </header>
      <Suspense fallback={<p className="text-text-sub">불러오는 중…</p>}>
        <Dashboard />
      </Suspense>
    </main>
  );
}

async function Dashboard() {
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  if (!auth.user) redirect("/login?next=/app");
  const { data: profile } = await supabase.from("profiles").select("credits").eq("id", auth.user.id).single();
  const credits = profile?.credits ?? 0;
  const { data: jobs } = await supabase
    .from("jobs")
    .select("id, status, original_name, created_at")
    .order("created_at", { ascending: false });
  return (
    <>
      <section className="flex flex-col gap-2 rounded-2xl border border-line bg-surface p-6">
        <p className="text-sm text-text-sub">{auth.user.email}</p>
        <p className="text-xl">
          무료로 <span className="font-mono text-accent">{credits}</span>곡 남았습니다
        </p>
      </section>
      <UploadForm userId={auth.user.id} credits={credits} />
      <h2 className="text-lg font-semibold">내 작업</h2>
      <JobList jobs={(jobs ?? []) as JobRow[]} />
    </>
  );
}
