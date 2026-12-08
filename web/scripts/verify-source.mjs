// 유입 경로(user_sources) RLS·RPC 검증: anon 키 + 임시 사용자로 실제 원격 DB를 친다.
// 작업·대기열을 건드리지 않으므로 워커가 켜져 있어도 안전하다. 끝에서 임시 사용자를 지우면 행이 cascade로 사라진다.
// 실행: npm run verify:source  (web/.env.local 필요)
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
const anon = createClient(url, anonKey, opts);
let failed = 0;
const check = (name, ok, detail = "") => {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${ok ? "" : `  ${detail}`}`);
  if (!ok) failed++;
};

async function makeUser(tag) {
  const email = `src-${tag}-${randomUUID().slice(0, 8)}@example.com`;
  const password = randomUUID();
  const { data, error } = await admin.auth.admin.createUser({ email, password, email_confirm: true });
  if (error) throw new Error(`createUser ${tag}: ${error.message}`);
  const client = createClient(url, anonKey, opts);
  const { error: e2 } = await client.auth.signInWithPassword({ email, password });
  if (e2) throw new Error(`signIn ${tag}: ${e2.message}`);
  return { id: data.user.id, client };
}

const args = (o) => ({ p_source: null, p_medium: null, p_campaign: null, p_content: null, p_term: null, p_ref: null, p_landing: "/", ...o });
const row = async (id) => (await admin.from("user_sources").select("*").eq("user_id", id).maybeSingle()).data;

const users = [];
try {
  const A = await makeUser("a");
  users.push(A);
  const B = await makeUser("b");
  users.push(B);

  // 27. 기록: 로그인한 본인만, 한 번만, 값은 걸러서
  const ra = await anon.rpc("record_first_touch", args({ p_source: "x" }));
  check("27 anon 기록 거절", !!ra.error);
  const r1 = await A.client.rpc("record_first_touch",
    args({ p_source: "Reddit_Choir<b>", p_medium: "community", p_campaign: "beta", p_content: "post01", p_ref: "www.Reddit.com", p_landing: "/mr-key?x=1" }));
  const a1 = await row(A.id);
  check("27 본인 기록 저장(소문자·걸러짐·www 뗌·쿼리 뗌)",
    !r1.error && a1?.utm_source === "reddit_choirb" && a1?.utm_medium === "community" && a1?.referrer_domain === "reddit.com" && a1?.landing_path === "/mr-key",
    r1.error?.message ?? JSON.stringify(a1));
  await A.client.rpc("record_first_touch", args({ p_source: "kakao" }));
  check("27 두 번째 기록은 덮지 않음(첫 터치)", (await row(A.id))?.utm_source === "reddit_choirb");
  const r0 = await B.client.rpc("record_first_touch", args({}));
  check("27 빈 값이면 행을 만들지 않음", !r0.error && (await row(B.id)) === null, r0.error?.message);

  // 28. 표 직접 접근 불가(읽기·쓰기)
  const sel = await A.client.from("user_sources").select("*");
  check("28 사용자 직접 읽기 불가", !!sel.error || (sel.data ?? []).length === 0, JSON.stringify(sel.data));
  const ins = await B.client.from("user_sources").insert({ user_id: B.id, utm_source: "forged" });
  check("28 사용자 직접 insert 불가", !!ins.error && (await row(B.id)) === null);
  await A.client.from("user_sources").update({ utm_source: "forged" }).eq("user_id", A.id);
  check("28 사용자 직접 update 반영 안 됨", (await row(A.id))?.utm_source === "reddit_choirb");
  const as = await anon.from("user_sources").select("*");
  check("28 anon 읽기 불가", !!as.error || (as.data ?? []).length === 0);

  // 29. 관리 RPC는 관리자만, 내부 함수는 아무도 직접 못 부름
  const x1 = await A.client.rpc("admin_external");
  const x2 = await anon.rpc("admin_external");
  const x3 = await A.client.rpc("admin_sources");
  const x4 = await anon.rpc("admin_sources");
  check("29 사용자·anon admin_external·admin_sources 거절", !!x1.error && !!x2.error && !!x3.error && !!x4.error);
  const i1 = await A.client.rpc("_is_internal_user", { p_uid: A.id });
  const i2 = await A.client.rpc("_clean_token", { p: "x", p_max: 64 });
  check("29 내부 함수 직접 호출 거절", !!i1.error && !!i2.error);
} catch (e) {
  console.error(e);
  failed++;
} finally {
  for (const u of users) await admin.auth.admin.deleteUser(u.id);
}

console.log(failed ? `\n${failed}개 실패` : "\n모두 통과");
process.exit(failed ? 1 : 0);
