// MR 키 조절 RLS·RPC 검증: anon 키 + 임시 사용자로 실제 원격 DB를 친다.
// 워커가 켜져 있어도 안전하다: 가짜 작업을 처음부터 done으로 넣고(MR 대기열에 들어가지 않음),
// 끝에서 임시 사용자를 지워 작업·키 요청이 cascade로 사라진다.
// 단, 새 워커(키 스레드)가 돌고 있으면 테스트 요청을 먼저 가져가 실패로 만들 수 있다 → 그 경우 26번만 건너뛴다.
// 실행: npm run verify:key  (web/.env.local 필요)
import { createClient } from "@supabase/supabase-js";
import { randomUUID } from "node:crypto";
import { execSync } from "node:child_process";
import { mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
if (!url || !anonKey || !serviceKey) {
  console.error("web/.env.local에 NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY가 필요합니다.");
  process.exit(1);
}

const opts = { auth: { persistSession: false, autoRefreshToken: false } };
const admin = createClient(url, serviceKey, opts);
const anon = createClient(url, anonKey, opts);
let failed = 0;
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok ? "" : `  ${detail}`}`);
  if (!ok) failed++;
};

async function makeUser(tag) {
  const email = `key-${tag}-${randomUUID().slice(0, 8)}@example.com`;
  const password = randomUUID();
  const { data, error } = await admin.auth.admin.createUser({ email, password, email_confirm: true });
  if (error) throw new Error(`createUser ${tag}: ${error.message}`);
  const client = createClient(url, anonKey, opts);
  const { error: e2 } = await client.auth.signInWithPassword({ email, password });
  if (e2) throw new Error(`signIn ${tag}: ${e2.message}`);
  return { id: data.user.id, client };
}

// service role은 jobs에 쓸 수 없다(워커는 RPC만 씀). 완료 상태 가짜 작업은 CLI(슈퍼유저)로 넣는다.
// MR 대기열(queued)을 거치지 않으므로 켜져 있는 워커가 가져가지 않는다.
const ROOT = resolve(import.meta.dirname, "..", "..");
function sql(q) {
  const dir = mkdtempSync(join(tmpdir(), "verify-key-"));
  const f = join(dir, "q.sql");
  writeFileSync(f, q);
  try {
    execSync(`npx.cmd supabase db query --remote --yes -f "${f}"`, { cwd: ROOT, stdio: "pipe" });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

function doneJob(user, expired = false) {
  const id = randomUUID();
  const p = `${user.id}/${id}`;
  const paths = JSON.stringify({ mr_restored_wav: `${p}/mr_restored.wav`, mr_restored_mp3: `${p}/mr_restored.mp3` });
  sql(`insert into public.jobs (id, user_id, status, original_name, input_path, output_paths, report, expires_at)
    values ('${id}', '${user.id}', 'done', 'key-test.mp3', '${p}/input.mp3', '${paths}'::jsonb, '{}'::jsonb,
            now() + interval '${expired ? "-1 minute" : "1 hour"}');`);
  return id;
}

const users = [];
try {
  const A = await makeUser("a");
  users.push(A);
  const B = await makeUser("b");
  users.push(B);
  const job = doneJob(A);

  // 23. 요청: 본인 완료 작업만, 반음은 정수 -6..+6(0 제외)
  const r1 = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: -2 });
  check("23 본인 작업 -2 요청 → queued", !r1.error && r1.data?.[0]?.status === "queued", r1.error?.message ?? JSON.stringify(r1.data));
  const r2 = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: -2 });
  check("23 같은 요청은 같은 행(중복 없음)", !r2.error && r2.data?.[0]?.id === r1.data?.[0]?.id, r2.error?.message);
  for (const bad of [0, 7, -7]) {
    const r = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: bad });
    check(`23 반음 ${bad} 거절`, r.error?.message?.includes("invalid_semitones"), r.error?.message);
  }
  const rf = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: 1.5 });
  check("23 소수 반음 거절", !!rf.error, rf.error?.message);
  const rb = await B.client.rpc("request_key_change", { p_job_id: job, p_semitones: 3 });
  check("23 남의 작업 거절(not_your_job)", rb.error?.message?.includes("not_your_job"), rb.error?.message);
  const ra = await anon.rpc("request_key_change", { p_job_id: job, p_semitones: 3 });
  check("23 anon 거절", !!ra.error);
  const expired = doneJob(A, true);
  const re = await A.client.rpc("request_key_change", { p_job_id: expired, p_semitones: 3 });
  check("23 만료 작업 거절", re.error?.message?.includes("not_your_job"), re.error?.message);

  // 24. 읽기: 본인 행만, 직접 쓰기 불가
  const { data: kA } = await A.client.from("key_requests").select("id, semitones, status").eq("job_id", job);
  check("24 본인 요청 보임", kA?.length === 1 && kA[0].semitones === -2, JSON.stringify(kA));
  const { data: kB } = await B.client.from("key_requests").select("id").eq("job_id", job);
  check("24 남의 요청 안 보임", (kB ?? []).length === 0, JSON.stringify(kB));
  const ins = await A.client.from("key_requests").insert({ job_id: job, user_id: A.id, semitones: 4 });
  check("24 직접 insert 불가", !!ins.error);
  await A.client.from("key_requests").update({ status: "done", output_path: "x" }).eq("job_id", job);
  const { data: kA2 } = await A.client.from("key_requests").select("status").eq("job_id", job).single();
  check("24 직접 update 반영 안 됨", kA2?.status !== "done", JSON.stringify(kA2));

  // 25. 워커 RPC는 service role만, 관리 RPC는 관리자만
  const w1 = await A.client.rpc("claim_next_key_request");
  const w2 = await A.client.rpc("complete_key_request", { p_id: 1, p_output_path: "x" });
  const w3 = await A.client.rpc("fail_key_request", { p_id: 1, p_error: "x" });
  const w4 = await anon.rpc("claim_next_key_request");
  check("25 사용자·anon 워커 RPC 거절", !!w1.error && !!w2.error && !!w3.error && !!w4.error, [w1, w2, w3, w4].map((r) => r.error?.message).join(" | "));
  const ad1 = await A.client.rpc("admin_key_requests");
  const ad2 = await anon.rpc("admin_key_requests");
  check("25 사용자·anon admin_key_requests 거절", !!ad1.error && !!ad2.error);

  // 26. 워커 흐름(service role): 가져오기 → 완료 → 캐시. 실패 → 다시 요청하면 queued
  //     실제 대기 키 요청이 있으면 그것을 건드리지 않도록, 대기열이 우리 것뿐일 때만 한다.
  const { data: others } = await admin.from("key_requests").select("id").in("status", ["queued", "processing"]).neq("user_id", A.id);
  if ((others ?? []).length) {
    console.log("SKIP  26 다른 사용자의 대기 키 요청이 있어 워커 흐름 검증을 건너뜀");
  } else {
    const c = await admin.rpc("claim_next_key_request");
    const row = c.data?.[0];
    if (!row) {
      console.log("SKIP  26 요청이 이미 다른 워커에 잡힘(새 워커 실행 중)");
    } else {
      check("26 claim이 원본 경로(WAV)와 함께 가져옴", !c.error && row.job_id === job && row.semitones === -2 && row.source_path?.endsWith("/mr_restored.wav"), c.error?.message ?? JSON.stringify(row));
      const outPath = `${A.id}/${job}/mr_key_m2.mp3`;
      const cp = await admin.rpc("complete_key_request", { p_id: row.id, p_output_path: outPath });
      const again = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: -2 });
      check("26 완료 뒤 같은 요청은 바로 done + 경로(캐시)", !cp.error && again.data?.[0]?.status === "done" && again.data?.[0]?.output_path === outPath, cp.error?.message ?? JSON.stringify(again.data));
      await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: 5 });
      const c5 = await admin.rpc("claim_next_key_request");
      if (c5.data?.[0]) await admin.rpc("fail_key_request", { p_id: c5.data[0].id, p_error: "test" });
      const retry = await A.client.rpc("request_key_change", { p_job_id: job, p_semitones: 5 });
      check("26 실패한 요청은 다시 누르면 queued", retry.data?.[0]?.status === "queued", JSON.stringify(retry.data));
    }
  }
} catch (e) {
  console.error(e);
  failed++;
} finally {
  // 사용자 삭제 → jobs·key_requests cascade
  for (const u of users) await admin.auth.admin.deleteUser(u.id);
}

console.log(failed ? `\n${failed}개 실패` : "\n모두 통과");
process.exit(failed ? 1 : 0);
