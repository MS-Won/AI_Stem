// 만료(업로드 24시간 경과) 작업의 음원·결과 파일을 지우고, 1년 지난 기록을 정리한다.
// pg_cron이 매시간 부른다. 이미 만료된 것만 지우므로 여러 번 불려도 결과가 같다.
// 대표 PC 워커(engine/src/mrengine/worker/main.py cleanup_expired)도 같은 일을 하며, 둘 중 먼저 도는 쪽이 지운다.
import { createClient } from "npm:@supabase/supabase-js@2";

type Job = { id: string; user_id: string; input_path: string };

Deno.serve(async () => {
  const url = Deno.env.get("SUPABASE_URL")!;
  const key = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  const db = createClient(url, key, { auth: { persistSession: false } });

  const { data, error } = await db.rpc("expired_jobs", { p_limit: 200 });
  if (error) return Response.json({ error: error.message }, { status: 500 });

  let deleted = 0;
  const failed: string[] = [];
  for (const job of (data ?? []) as Job[]) {
    try {
      const up = await db.storage.from("uploads").remove([job.input_path]);
      if (up.error) throw up.error;
      const prefix = `${job.user_id}/${job.id}`;
      const { data: files, error: le } = await db.storage.from("results").list(prefix, { limit: 1000 });
      if (le) throw le;
      if (files?.length) {
        const rm = await db.storage.from("results").remove(files.map((f) => `${prefix}/${f.name}`));
        if (rm.error) throw rm.error;
      }
      const mk = await db.rpc("mark_files_deleted", { p_job_id: job.id });
      if (mk.error) throw mk.error;
      deleted++;
    } catch (e) {
      failed.push(`${job.id}: ${e instanceof Error ? e.message : String(e)}`);
    }
  }
  const purged = await db.rpc("purge_old_jobs");
  return Response.json({ deleted, failed, purged: purged.data ?? null, purgeError: purged.error?.message ?? null });
});
