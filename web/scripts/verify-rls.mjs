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

// 운영 DB를 건드리므로 워커가 꺼져 있고 실제 대기 작업이 없을 때만 돈다 (워커의 작업을 되돌리지 않도록)
{
  const { data: ws } = await admin.from("worker_status").select("last_seen").single();
  if (ws && Date.now() - new Date(ws.last_seen).getTime() < 60_000) {
    console.error("워커가 실행 중입니다(1분 안에 생존 신호). 워커를 끄고 1분 뒤 다시 실행하세요.");
    process.exit(1);
  }
  const { data: busy, error } = await admin.from("jobs").select("id").in("status", ["queued", "processing"]);
  if (error || busy.length) {
    console.error(error ? `jobs 조회 실패: ${error.message}` : `처리 대기·처리 중 작업 ${busy.length}개가 있습니다. 비운 뒤 실행하세요.`);
    process.exit(1);
  }
}

// Beta(크레딧 무제한) 스위치: 1~16은 크레딧 규칙을 보려고 끄고 돌린 뒤, 17~19에서 켜고, 끝에서 원래대로 되돌린다.
const { data: flag, error: flagErr } = await admin.from("app_flags").select("beta").eq("id", 1).single();
if (flagErr) {
  console.error(`app_flags 조회 실패: ${flagErr.message}`);
  process.exit(1);
}
const betaBefore = flag.beta;
const setBeta = async (v) => {
  const { error } = await admin.from("app_flags").update({ beta: v }).eq("id", 1);
  if (error) throw new Error(`app_flags 수정 실패: ${error.message}`);
};
await setBeta(false);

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

  // 9. 워커 전용 RPC는 일반 사용자가 못 부름
  const w1 = await A.client.rpc("claim_next_job");
  const w2 = await A.client.rpc("fail_job", { p_job_id: job1, p_error: "x" });
  const w3 = await A.client.rpc("requeue_stale_jobs");
  check("9 사용자 claim/fail/requeue 거절", !!w1.error && !!w2.error && !!w3.error, [w1, w2, w3].map((r) => r.error?.message).join(" | "));

  // 10. service role이 가져옴. 실제 대기 작업이 더 오래됐을 수 있으므로 A의 작업이 나올 때까지 가져오고,
  //     끝에서 requeue_stale_jobs로 전부 되돌린다.
  const claimA = async () => {
    for (let i = 0; i < 50; i++) {
      const { data, error } = await admin.rpc("claim_next_job");
      if (error) throw new Error(`claim: ${error.message}`);
      if (!data?.length) return null;
      if (data[0].user_id === A.id) return data[0];
    }
    return null;
  };
  const c1 = await claimA();
  check("10 claim이 A의 가장 오래된 작업을 processing으로", c1?.id === job1 && c1?.status === "processing", JSON.stringify(c1));
  const stA = async (id) => (await A.client.from("jobs").select("status, output_paths, error").eq("id", id).single()).data;
  check("10 A가 보는 상태 processing", (await stA(job1))?.status === "processing");

  // 11. 실패 → 환불 1번만
  const f1 = await admin.rpc("fail_job", { p_job_id: job1, p_error: "테스트 실패" });
  check("11 fail_job 성공", !f1.error, f1.error?.message);
  const s11 = await stA(job1);
  check("11 status failed, error 기록", s11?.status === "failed" && s11?.error === "테스트 실패", JSON.stringify(s11));
  check("11 크레딧 +1 (0→1)", (await credits(A)) === 1, `got ${await credits(A)}`);
  const { data: refunds } = await A.client.from("credit_ledger").select("reason").eq("reason", "job_refund");
  check("11 원장 job_refund 1행", refunds?.length === 1, JSON.stringify(refunds));
  await admin.rpc("fail_job", { p_job_id: job1, p_error: "again" });
  check("11 두 번째 fail_job은 환불 안 함", (await credits(A)) === 1);

  // 12. 끊긴 작업 재대기
  const c2 = await claimA();
  check("12 두 번째 작업 claim", c2?.id === job3, JSON.stringify(c2));
  const rq = await admin.rpc("requeue_stale_jobs");
  check("12 requeue_stale_jobs ≥ 1", !rq.error && rq.data >= 1, rq.error?.message ?? String(rq.data));
  check("12 다시 queued", (await stA(job3))?.status === "queued");

  // 13. 완료
  const c3 = await claimA();
  const paths = { mr_restored_mp3: `${A.id}/${job3}/mr_restored.mp3` };
  const cp = await admin.rpc("complete_job", { p_job_id: c3?.id, p_output_paths: paths, p_report: { ok: true } });
  const s13 = await stA(job3);
  check("13 complete_job → done, output_paths 일치", !cp.error && s13?.status === "done" && s13?.output_paths?.mr_restored_mp3 === paths.mr_restored_mp3, cp.error?.message ?? JSON.stringify(s13));

  // 15. 같은 작업이 두 번 끊기면(워커를 죽이는 파일) 대기열을 막지 않도록 실패+환불
  const before15 = await credits(A);
  const job5 = randomUUID();
  const r15 = await A.client.rpc("create_job", { p_job_id: job5, p_input_path: `${A.id}/${job5}/input.mp3`, p_original_name: "crash.mp3" });
  check("15 작업 생성", !r15.error, r15.error?.message);
  await claimA();
  await admin.rpc("requeue_stale_jobs");
  check("15 첫 번째 끊김은 다시 queued", (await stA(job5))?.status === "queued");
  await claimA();
  await admin.rpc("requeue_stale_jobs");
  const s15 = await stA(job5);
  check("15 두 번째 끊김은 failed", s15?.status === "failed" && !!s15?.error, JSON.stringify(s15));
  check("15 크레딧은 생성 전과 같음(차감 후 환불)", (await credits(A)) === before15, `got ${await credits(A)} want ${before15}`);

  // 16. 대기 순서: 본인 queued 작업만, 앞에 있는 작업 수 + 1
  const qb1 = randomUUID();
  const qb2 = randomUUID();
  await B.client.rpc("create_job", { p_job_id: qb1, p_input_path: `${B.id}/${qb1}/input.mp3`, p_original_name: "q1.mp3" });
  await B.client.rpc("create_job", { p_job_id: qb2, p_input_path: `${B.id}/${qb2}/input.mp3`, p_original_name: "q2.mp3" });
  const p1 = await B.client.rpc("queue_position", { p_job_id: qb1 });
  const p2 = await B.client.rpc("queue_position", { p_job_id: qb2 });
  check("16 대기 순서 1, 2", p1.data === 1 && p2.data === 2, `${p1.error?.message ?? p1.data} / ${p2.error?.message ?? p2.data}`);
  const pa = await A.client.rpc("queue_position", { p_job_id: qb2 });
  check("16 남의 작업은 null", !pa.error && pa.data === null, pa.error?.message ?? String(pa.data));
  const pn = await anon.rpc("queue_position", { p_job_id: qb2 });
  check("16 anon 거절", !!pn.error);

  // 17. Beta: 차감 없음, 동시 대기 3개 제한
  await setBeta(true);
  const C = await makeUser("c");
  users.push(C);
  const cJobs = [];
  for (let i = 0; i < 3; i++) {
    const id = randomUUID();
    const r = await C.client.rpc("create_job", { p_job_id: id, p_input_path: `${C.id}/${id}/input.mp3`, p_original_name: `b${i}.mp3` });
    if (!r.error) cJobs.push(id);
  }
  check("17 Beta 3곡 생성", cJobs.length === 3);
  check("17 Beta 크레딧 차감 없음(2 유지)", (await credits(C)) === 2, `got ${await credits(C)}`);
  const id4 = randomUUID();
  const r4b = await C.client.rpc("create_job", { p_job_id: id4, p_input_path: `${C.id}/${id4}/input.mp3`, p_original_name: "b3.mp3" });
  check("17 Beta 4곡째 거절(too_many_active)", r4b.error?.message?.includes("too_many_active"), r4b.error?.message);
  const { data: cl } = await C.client.from("credit_ledger").select("reason").eq("reason", "job_charge");
  check("17 Beta 차감 기록 없음", (cl ?? []).length === 0);
  // Beta 작업이 실패해도 환불(크레딧 증가) 없음
  let cc = null;
  for (let i = 0; i < 50 && !cc; i++) {
    const { data } = await admin.rpc("claim_next_job");
    if (!data?.length) break;
    if (data[0].user_id === C.id) cc = data[0];
  }
  await admin.rpc("fail_job", { p_job_id: cc?.id, p_error: "x" });
  check("17 차감 없던 작업은 환불 없음", (await credits(C)) === 2, `got ${await credits(C)}`);

  // 18. 피드백: 본인 작업만, 남의 피드백은 안 보임
  const fb = await C.client.rpc("submit_feedback", { p_job_id: cJobs[1], p_rating: "bad", p_comment: "1:23에 먹먹함", p_marks: [83.2] });
  check("18 본인 작업 피드백 저장", !fb.error, fb.error?.message);
  const fbOther = await B.client.rpc("submit_feedback", { p_job_id: cJobs[1], p_rating: "good", p_comment: "", p_marks: [] });
  check("18 남의 작업 피드백 거절", !!fbOther.error);
  const { data: fbB } = await B.client.from("feedback").select("id");
  check("18 남의 피드백 안 보임", (fbB ?? []).length === 0, JSON.stringify(fbB));
  const fbBad = await C.client.rpc("submit_feedback", { p_job_id: cJobs[1], p_rating: "meh", p_comment: "", p_marks: [] });
  check("18 잘못된 평가값 거절", !!fbBad.error);

  // 19. 관리 RPC는 관리자만
  const ad = await C.client.rpc("admin_jobs", { p_limit: 5 });
  check("19 일반 사용자 admin_jobs 거절", !!ad.error);
  const ad2 = await anon.rpc("admin_jobs", { p_limit: 5 });
  check("19 anon admin_jobs 거절", !!ad2.error);

  // 20. 파일 삭제 표시: 처리방침 개정 시행(2026-12-16 KST) 전 작업은 이름을 지우고, 그 뒤 작업은 '(삭제됨) 원래이름'으로 남김.
  //     1년 지난 기록 정리 함수는 service role만
  const { data: before } = await C.client.from("jobs").select("original_name").eq("id", cJobs[2]).single();
  const md = await admin.rpc("mark_files_deleted", { p_job_id: cJobs[2] });
  const { data: nm } = await C.client.from("jobs").select("original_name, files_deleted_at").eq("id", cJobs[2]).single();
  const keepName = Date.now() >= Date.parse("2026-12-16T00:00:00+09:00");
  const ext = before?.original_name?.match(/\.[A-Za-z0-9]{1,5}$/)?.[0] ?? "";
  const wantName = keepName ? `(삭제됨) ${before?.original_name}` : `(삭제됨)${ext}`;
  check("20 파일 삭제 표시 시 이름 처리(시행일 기준)", !md.error && nm?.original_name === wantName && !!nm?.files_deleted_at, md.error?.message ?? JSON.stringify(nm));
  const md2 = await admin.rpc("mark_files_deleted", { p_job_id: cJobs[2] });
  const { data: nm2 } = await C.client.from("jobs").select("original_name").eq("id", cJobs[2]).single();
  check("20 두 번 표시해도 이름 그대로", !md2.error && nm2?.original_name === wantName, JSON.stringify(nm2));
  const pu = await admin.rpc("purge_old_jobs");
  check("20 purge_old_jobs 실행(service role)", !pu.error && typeof pu.data === "number", pu.error?.message);
  const puC = await C.client.rpc("purge_old_jobs");
  check("20 사용자 purge_old_jobs 거절", !!puC.error);

  // 21. 품질 분석 기록(사용자와 끊긴 표): 사용자·익명은 읽기·쓰기 불가, 관리 RPC는 관리자만
  const qa1 = await C.client.from("job_analysis").select("id");
  check("21 사용자 job_analysis 읽기 0행 또는 거절", !!qa1.error || (qa1.data ?? []).length === 0, JSON.stringify(qa1.data));
  const qa2 = await anon.from("job_analysis").select("id");
  check("21 anon job_analysis 읽기 0행 또는 거절", !!qa2.error || (qa2.data ?? []).length === 0);
  const qa3 = await C.client.rpc("save_analysis", { p_schema_version: 1, p_file_info: {}, p_quality: {} });
  const qa4 = await anon.rpc("save_analysis", { p_schema_version: 1, p_file_info: {}, p_quality: {} });
  check("21 사용자·anon save_analysis 거절", !!qa3.error && !!qa4.error, [qa3, qa4].map((r) => r.error?.message).join(" | "));
  const qa5 = await C.client.rpc("admin_quality", { p_days: 7 });
  const qa6 = await anon.rpc("admin_quality", { p_days: 7 });
  check("21 사용자·anon admin_quality 거절", !!qa5.error && !!qa6.error);

  // 22. 저장소 사용량(Stem 건너뜀 판단): 워커(service role)만, 관리 RPC는 관리자만
  const su1 = await C.client.rpc("storage_usage_bytes");
  const su2 = await anon.rpc("storage_usage_bytes");
  check("22 사용자·anon storage_usage_bytes 거절", !!su1.error && !!su2.error, [su1, su2].map((r) => r.error?.message).join(" | "));
  const as1 = await C.client.rpc("admin_storage");
  const as2 = await anon.rpc("admin_storage");
  check("22 사용자·anon admin_storage 거절", !!as1.error && !!as2.error);
  const su3 = await admin.rpc("storage_usage_bytes");
  check("22 service role storage_usage_bytes 숫자", !su3.error && Number.isFinite(Number(su3.data)), su3.error?.message ?? String(su3.data));

  // 23. 축가: 완성본 굽기 요청·설정 저장은 본인의 완료된 wedding 작업만, 표는 본인 것만 읽기, 워커 RPC는 service role만
  const wj = randomUUID();
  const rw = await A.client.rpc("create_job", { p_job_id: wj, p_input_path: `${A.id}/${wj}/input.mp3`, p_original_name: "축가.mp3", p_tool: "wedding" });
  check("23 wedding 작업 생성", !rw.error, rw.error?.message);
  const early = await A.client.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 0 });
  check("23 완료 전 굽기 요청 거절", early.error?.message?.includes("not_your_job"), early.error?.message);
  const cw = await claimA();
  const cwd = await admin.rpc("complete_job", { p_job_id: cw?.id, p_output_paths: {}, p_report: {} });
  check("23 wedding 작업 완료", cw?.id === wj && !cwd.error, cwd.error?.message ?? JSON.stringify(cw));
  const rr1 = await A.client.rpc("request_render", { p_job_id: wj, p_edit: { trim: [0, 60] }, p_key: -2 });
  const rr2 = await A.client.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 0 });
  check("23 굽기 요청 생성, 굽는 중엔 같은 요청 반환", !rr1.error && rr1.data?.length === 1 && rr2.data?.[0]?.id === rr1.data[0].id, rr1.error?.message ?? rr2.error?.message);
  const rrB = await B.client.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 0 });
  const rrN = await anon.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 0 });
  check("23 남·anon 굽기 요청 거절", !!rrB.error && !!rrN.error, [rrB, rrN].map((r) => r.error?.message).join(" | "));
  const rrK = await A.client.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 9 });
  const rrG = await A.client.rpc("request_render", { p_job_id: wj, p_edit: {}, p_key: 0, p_guide_db: 0 });
  check("23 잘못된 키·가이드 크기 거절", rrK.error?.message?.includes("invalid_key") && rrG.error?.message?.includes("invalid_guide_db"), [rrK, rrG].map((r) => r.error?.message).join(" | "));
  const rrMr = await A.client.rpc("request_render", { p_job_id: job3, p_edit: {}, p_key: 0 });
  check("23 MR 작업에는 굽기 요청 거절", rrMr.error?.message?.includes("not_your_job"), rrMr.error?.message);
  const { data: rqA } = await A.client.from("render_requests").select("id");
  const { data: rqB } = await B.client.from("render_requests").select("id");
  const rqN = await anon.from("render_requests").select("id");
  check("23 render_requests 본인 것만 보임", rqA?.length === 1 && (rqB ?? []).length === 0 && (!!rqN.error || (rqN.data ?? []).length === 0), JSON.stringify({ rqA, rqB }));
  const rqIns = await A.client.from("render_requests").insert({ job_id: wj, user_id: A.id, edit: {}, key: 0, guide_db: -12 });
  check("23 render_requests 직접 insert 불가", !!rqIns.error);
  const wr1 = await A.client.rpc("claim_next_render_request");
  const wr2 = await A.client.rpc("complete_render_request", { p_id: rr1.data?.[0]?.id ?? 0, p_outputs: {} });
  const wr3 = await A.client.rpc("fail_render_request", { p_id: rr1.data?.[0]?.id ?? 0, p_error: "x" });
  check("23 사용자 굽기 워커 RPC 거절", !!wr1.error && !!wr2.error && !!wr3.error, [wr1, wr2, wr3].map((r) => r.error?.message).join(" | "));
  const sd1 = await A.client.rpc("save_wedding_draft", { p_job_id: wj, p_settings: { key: -2 } });
  const sd2 = await A.client.rpc("save_wedding_draft", { p_job_id: wj, p_settings: { key: -1 } });
  const { data: dA } = await A.client.from("wedding_drafts").select("settings");
  check("23 설정 저장·덮어쓰기", !sd1.error && !sd2.error && dA?.length === 1 && dA[0].settings?.key === -1, sd1.error?.message ?? sd2.error?.message ?? JSON.stringify(dA));
  const sdB = await B.client.rpc("save_wedding_draft", { p_job_id: wj, p_settings: { key: 0 } });
  const sdN = await anon.rpc("save_wedding_draft", { p_job_id: wj, p_settings: { key: 0 } });
  const { data: dB } = await B.client.from("wedding_drafts").select("job_id");
  check("23 남·anon 설정 저장 거절, 남의 설정 안 보임", !!sdB.error && !!sdN.error && (dB ?? []).length === 0, [sdB, sdN].map((r) => r.error?.message).join(" | "));

  // 14. 없는 작업은 조용히 무시, worker_status는 읽기만
  const ghost = randomUUID();
  const g1 = await admin.rpc("complete_job", { p_job_id: ghost, p_output_paths: {}, p_report: {} });
  const g2 = await admin.rpc("fail_job", { p_job_id: ghost, p_error: "x" });
  check("14 없는 작업 complete/fail 오류 없음", !g1.error && !g2.error, [g1, g2].map((r) => r.error?.message).join(" | "));
  const ws = await A.client.from("worker_status").select("id, last_seen");
  check("14 사용자 worker_status 읽기", !ws.error && ws.data?.length === 1, ws.error?.message);
  await A.client.from("worker_status").update({ last_seen: "2000-01-01T00:00:00Z" }).eq("id", 1);
  const ws2 = await A.client.from("worker_status").select("last_seen").single();
  check("14 사용자 worker_status 수정 불가", !ws2.data?.last_seen?.startsWith("2000"), JSON.stringify(ws2.data));

  await admin.storage.from("uploads").remove([path1]);
} catch (e) {
  console.error(e);
  failed++;
} finally {
  await admin.rpc("requeue_stale_jobs");
  await setBeta(betaBefore).catch((e) => console.error(e.message)); // 10·12에서 잡았던 실제 대기 작업을 되돌린다
  for (const u of users) await admin.auth.admin.deleteUser(u.id);
}

console.log(failed ? `\n${failed}개 실패` : "\n모두 통과");
process.exit(failed ? 1 : 0);
