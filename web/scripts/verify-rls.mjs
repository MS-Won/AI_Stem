// RLS·크레딧 검증: anon 키 + 일반 사용자 로그인으로 실제 원격 DB를 친다.
// (supabase db query --linked는 슈퍼유저라 RLS를 우회하므로 검증이 아니다.)
// 실행: npm run verify:rls  (web/.env.local 필요)
import { createClient } from "@supabase/supabase-js";
import { randomUUID } from "node:crypto";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
const serviceKey = process.env.SUPABASE_SERVICE_ROLE_KEY;
if (!url || !anonKey || !serviceKey) {
  console.error("web/.env.local에 NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY가 필요합니다.");
  process.exit(1);
}

const opts = { auth: { persistSession: false, autoRefreshToken: false } };
const admin = createClient(url, serviceKey, opts);
let failed = 0;
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok ? "" : `  ${detail}`}`);
  if (!ok) failed++;
};

async function makeUser(tag) {
  const email = `rls-${tag}-${randomUUID().slice(0, 8)}@example.com`;
  const password = randomUUID();
  const { data, error } = await admin.auth.admin.createUser({ email, password, email_confirm: true });
  if (error) throw new Error(`createUser ${tag}: ${error.message}`);
  const client = createClient(url, anonKey, opts);
  const { error: e2 } = await client.auth.signInWithPassword({ email, password });
  if (e2) throw new Error(`signIn ${tag}: ${e2.message}`);
  return { id: data.user.id, client };
}

const credits = async (u) => (await u.client.from("profiles").select("credits").eq("id", u.id).single()).data?.credits;
const tiny = new Blob([new Uint8Array([0x49, 0x44, 0x33, 0x04])], { type: "audio/mpeg" });

const users = [];
try {
  const A = await makeUser("a");
  users.push(A);
  const B = await makeUser("b");
  users.push(B);

  // 1. 가입 보너스
  check("1 가입 시 크레딧 2", (await credits(A)) === 2, `got ${await credits(A)}`);
  const { data: led } = await A.client.from("credit_ledger").select("delta, reason");
  check("1 원장에 signup_bonus +2 1행", led?.length === 1 && led[0].delta === 2 && led[0].reason === "signup_bonus", JSON.stringify(led));

  // 2. 업로드 + 작업 생성
  const job1 = randomUUID();
  const path1 = `${A.id}/${job1}/input.mp3`;
  const up = await A.client.storage.from("uploads").upload(path1, tiny, { contentType: "audio/mpeg" });
  check("2 본인 폴더 업로드", !up.error, up.error?.message);
  const r1 = await A.client.rpc("create_job", { p_job_id: job1, p_input_path: path1, p_original_name: "#13 낡은 침대.mp3" });
  check("2 create_job 성공", !r1.error && r1.data === job1, r1.error?.message);
  const { data: jobsA } = await A.client.from("jobs").select("id, status, original_name");
  check("2 jobs 1행 queued, 원래 이름 보존", jobsA?.length === 1 && jobsA[0].status === "queued" && jobsA[0].original_name === "#13 낡은 침대.mp3", JSON.stringify(jobsA));
  check("2 크레딧 1", (await credits(A)) === 1);

  // 3. 같은 job id 두 번
  const r2 = await A.client.rpc("create_job", { p_job_id: job1, p_input_path: path1, p_original_name: "x.mp3" });
  check("3 같은 job id 재요청 거절", !!r2.error);
  check("3 크레딧 여전히 1", (await credits(A)) === 1);

  // 4. 남의 경로
  const job2 = randomUUID();
  const r3 = await A.client.rpc("create_job", { p_job_id: job2, p_input_path: `${B.id}/${job2}/input.mp3`, p_original_name: "x.mp3" });
  check("4 남의 경로 거절(invalid_path)", r3.error?.message?.includes("invalid_path"), r3.error?.message);

  // 5. B는 A의 것을 못 봄
  const { data: jobsB } = await B.client.from("jobs").select("id");
  check("5 B에게 A의 jobs 안 보임", (jobsB ?? []).length === 0, JSON.stringify(jobsB));
  const { data: ledB } = await B.client.from("credit_ledger").select("user_id");
  check("5 B의 원장에는 B 것만", (ledB ?? []).every((r) => r.user_id === B.id), JSON.stringify(ledB));
  const dl = await B.client.storage.from("uploads").download(path1);
  check("5 B가 A의 업로드 다운로드 불가", !!dl.error);
  const upB = await B.client.storage.from("uploads").upload(`${A.id}/x/input.mp3`, tiny, { contentType: "audio/mpeg" });
  check("5 B가 A 폴더에 업로드 불가", !!upB.error);

  // 6. 직접 쓰기 불가
  await A.client.from("profiles").update({ credits: 99 }).eq("id", A.id);
  check("6 profiles.credits 직접 수정 반영 안 됨", (await credits(A)) === 1);
  const ins = await A.client.from("jobs").insert({ id: randomUUID(), user_id: A.id, original_name: "x", input_path: "x" });
  check("6 jobs 직접 insert 불가", !!ins.error);

  // 7. 로그인 안 한 anon
  const anon = createClient(url, anonKey, opts);
  const aj = await anon.from("jobs").select("id");
  check("7 anon jobs 0행 또는 거절", !!aj.error || (aj.data ?? []).length === 0);
  const ap = await anon.from("profiles").select("id");
  check("7 anon profiles 0행 또는 거절", !!ap.error || (ap.data ?? []).length === 0);
  const ar = await anon.rpc("create_job", { p_job_id: randomUUID(), p_input_path: "x", p_original_name: "x" });
  check("7 anon create_job 거절", !!ar.error);

  // 8. 크레딧 소진
  const job3 = randomUUID();
  const r4 = await A.client.rpc("create_job", { p_job_id: job3, p_input_path: `${A.id}/${job3}/input.mp3`, p_original_name: "b.mp3" });
  check("8 두 번째 작업 성공", !r4.error, r4.error?.message);
  check("8 크레딧 0", (await credits(A)) === 0);
  const job4 = randomUUID();
  const r5 = await A.client.rpc("create_job", { p_job_id: job4, p_input_path: `${A.id}/${job4}/input.mp3`, p_original_name: "c.mp3" });
  check("8 세 번째 거절(no_credits)", r5.error?.message?.includes("no_credits"), r5.error?.message);
  check("8 크레딧 여전히 0", (await credits(A)) === 0);

  await admin.storage.from("uploads").remove([path1]);
} catch (e) {
  console.error(e);
  failed++;
} finally {
  for (const u of users) await admin.auth.admin.deleteUser(u.id);
}

console.log(failed ? `\n${failed}개 실패` : "\n모두 통과");
process.exit(failed ? 1 : 0);
