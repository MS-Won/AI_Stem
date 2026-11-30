# Phase 1 2단계: 웹 뼈대 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 로그인한 사용자가 곡을 올리면 크레딧 1개가 차감되고 `jobs`에 `queued` 작업이 생기며, 본인 작업만 보이는 웹 뼈대를 배포 URL까지 만든다.

**Architecture:** `web/`에 Next.js(App Router) 앱, 저장소 루트 `supabase/migrations/`에 SQL 마이그레이션을 두고 원격 프로젝트 `mlsdwlotrsvzzlqsgivl`에 `supabase db push`로 올린다(Docker 없음 → 로컬 Supabase 안 씀). 파일은 브라우저에서 Supabase Storage로 바로 올리고(Vercel 요청 본문 4.5MB 한도 회피), 크레딧 차감과 작업 생성은 `create_job` RPC 하나가 한 트랜잭션으로 한다. 사용자는 테이블에 직접 쓰지 못하고 RLS로 본인 행만 읽는다.

**Tech Stack:** Next.js(설치되는 최신, 16.x 예상) + React 19 + TypeScript + Tailwind v4 + Vitest, `@supabase/supabase-js` + `@supabase/ssr`, Supabase CLI(`npx supabase`, 3.4.0 확인), Vercel.

**Spec:** `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md` §6, `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md` §8 2단계. 디자인 토큰: `docs/company/design/2026-11-26-mvp-screens.md`.

## Global Constraints

- 로그인은 **Google만** (2026-11-26 대표 결정). 카카오는 만들지 않는다.
- 무료 한도: 가입 시 **2곡**(크레딧 2). 작업 1개 = 크레딧 1. 모든 증감은 `credit_ledger`에 기록한다 (결제를 나중에 붙이기 위해).
- RLS 검증은 **anon 키 + 일반 사용자 로그인**으로 한다. `supabase db query --linked`는 슈퍼유저라 RLS를 우회하므로 검증으로 치지 않는다.
- 업로드·결과 파일은 비공개 버킷. 24시간 삭제는 3단계에서 하지만, `jobs.expires_at = created_at + 24시간`은 지금 넣는다.
- Storage 키에는 ASCII만 쓴다 (`<user_id>/<job_id>/input.<ext>`). 원래 파일 이름(한글·`#` 포함)은 `jobs.original_name`에 따로 저장한다.
- 업로드 허용: 확장자 `mp3, wav, flac, m4a`, 최대 **50MB** (Supabase 무료 요금제 업로드 한도).
- 화면 글자는 한국어. 색·글꼴은 디자인 토큰 문서의 값을 CSS 변수로 그대로 쓴다 (바탕 `#151515`, 면 `#1D1D1B`, 선 `#383835`, 글자 `#FFFBEB`, 보조 `#B8B8B8`, 강조 `#FF4A5F`, 강조 위 글자 `#151515`). 이번 단계 화면은 기능 확인용 최소 화면이고, 시안대로의 구현은 4단계다.
- 비밀값(`.env.local`, service role 키, DB 비밀번호)은 커밋하지 않는다. `web/.env.example`에 이름만 둔다. service role 키는 브라우저 코드에 절대 넣지 않는다 (`NEXT_PUBLIC_` 금지).
- 외부 라이브러리 API는 이 계획서 예시를 믿지 말고 설치된 버전의 문서·타입을 확인한다 (특히 Next.js 16의 `middleware` → `proxy` 이름 변경, `@supabase/ssr` 쿠키 API).
- 커밋 메시지는 한국어로 이유를 남긴다. 테스트가 통과한 뒤에만 커밋한다.

## Review Focus

1. 크레딧 0인 사용자가 올림 → RPC가 거절하고, 화면에 "무료 사용 횟수를 다 썼습니다" 안내, 이미 올라간 파일은 지운다. (Task 4 `startJob` 테스트, Task 2 검증 스크립트)
2. 한글·`#`·공백이 든 파일 이름(`#13 낡은 침대.mp3`) → Storage 키는 `input.mp3`, `original_name`은 그대로 보존. (Task 1 `buildInputPath` 테스트)
3. 올리기 버튼 두 번 클릭 → 작업·차감이 한 번만. (버튼 비활성 + `create_job`이 같은 `p_job_id`로 두 번 불리면 두 번째는 실패, Task 2 검증 스크립트)
4. 로그인 콜백의 `next` 파라미터로 외부 사이트로 보내기(open redirect) → 내부 경로만 허용. (Task 3 `safeNextPath` 테스트)
5. 사용자가 REST로 자기 `profiles.credits`를 올리거나 남의 경로로 작업을 만들기 → 거절. (Task 2 검증 스크립트)

---

### Task 0: 대표 준비 작업 (사람이 함, 코드 없음)

구현 전에 기획실이 대표에게 안내하고 값을 받는다. 받은 값은 `web/.env.local`(커밋 안 됨)에 넣는다.

- [ ] **Step 1:** Supabase 대시보드 → Project Settings → API에서 `Project URL`, `anon`(publishable) 키, `service_role`(secret) 키. Database 비밀번호(없으면 재설정).
- [ ] **Step 2:** Google Cloud Console에서 OAuth 클라이언트(웹 애플리케이션) 생성. 승인된 리디렉션 URI: `https://mlsdwlotrsvzzlqsgivl.supabase.co/auth/v1/callback`. 클라이언트 ID·비밀을 Supabase → Authentication → Providers → Google에 넣고 켠다.
- [ ] **Step 3:** Supabase → Authentication → URL Configuration: Site URL `http://localhost:3000`, Redirect URLs에 `http://localhost:3000/**` 추가 (배포 URL은 Task 5에서 추가).
- [ ] **Step 4:** 확인: Authentication → Providers에서 Email 제공자가 켜져 있어야 한다 (화면에는 안 쓰지만 Task 2 검증 스크립트가 테스트 사용자를 비밀번호로 로그인시킨다).

`web/.env.example`:
```
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=   # 검증 스크립트와 3단계 워커 전용. 브라우저 코드에서 쓰지 않는다.
```

---

### Task 1: web/ 뼈대, 디자인 토큰, 파일 검사 함수

**Files:**
- Create: `web/` (create-next-app: TypeScript, App Router, Tailwind, ESLint, `src/` 사용, import alias `@/*`)
- Create: `web/vitest.config.ts`, `web/.env.example`
- Modify: `web/src/app/globals.css` (토큰), `web/src/app/layout.tsx` (`lang="ko"`, 제목 "MS Audio", 글꼴), `web/src/app/page.tsx` (임시 랜딩: 로고 글자 + "합창이 빠져도 반주는 그대로." + `/login` 버튼)
- Create: `web/src/lib/audio-file.ts`
- Test: `web/src/lib/audio-file.test.ts`

**Interfaces:**
- Produces:
  - `MAX_UPLOAD_BYTES = 50 * 1024 * 1024`, `ALLOWED_EXTS = ["mp3","wav","flac","m4a"] as const`
  - `type AudioCheck = { ok: true; ext: string } | { ok: false; reason: string }`
  - `checkAudioFile(name: string, size: number): AudioCheck` — 확장자는 소문자로 비교, `ext`는 소문자로 반환
  - `buildInputPath(userId: string, jobId: string, ext: string): string` → `` `${userId}/${jobId}/input.${ext}` ``

- [ ] **Step 1:** `npx create-next-app@latest web --ts --app --tailwind --eslint --src-dir --import-alias "@/*" --use-npm` 후 `npm i -D vitest` (필요하면 `vite-tsconfig-paths`), `package.json`에 `"test": "vitest run"`. 저장소 루트 `.gitignore`가 이미 `.env*`, `node_modules/`를 막는지 확인 (막는다). `web/`에 생긴 `.gitignore`는 그대로 둔다.
- [ ] **Step 2: 실패하는 테스트 작성** `web/src/lib/audio-file.test.ts`
  ```ts
  expect(checkAudioFile("#13 낡은 침대.MP3", 12_000_000)).toEqual({ ok: true, ext: "mp3" });
  expect(checkAudioFile("a.wav", MAX_UPLOAD_BYTES)).toEqual({ ok: true, ext: "wav" });
  expect(checkAudioFile("a.wav", MAX_UPLOAD_BYTES + 1)).toEqual({ ok: false, reason: "파일이 50MB를 넘습니다." });
  expect(checkAudioFile("a.ogg", 10)).toEqual({ ok: false, reason: "mp3, wav, flac, m4a 파일만 올릴 수 있습니다." });
  expect(checkAudioFile("noext", 10).ok).toBe(false);
  expect(checkAudioFile("a.mp3", 0)).toEqual({ ok: false, reason: "빈 파일입니다." });
  expect(buildInputPath("u1", "j1", "mp3")).toBe("u1/j1/input.mp3");
  ```
- [ ] **Step 3:** `cd web && npm test` → FAIL (모듈 없음)
- [ ] **Step 4:** `audio-file.ts` 구현. `globals.css`에 `:root`의 CSS 변수(`--bg --surface --line --text --text-sub --accent --on-accent`)와 Tailwind v4 `@theme`로 같은 이름의 색 등록, `body` 배경·글자 지정. 글꼴: `next/font/google`의 TASA Orbiter(설치된 next/font에 없으면 Google Fonts `<link>`), JetBrains Mono, 한글은 `"Apple SD Gothic Neo","Malgun Gothic",sans-serif` 폴백.
- [ ] **Step 5:** `npm test` PASS, `npm run build` 성공, `npm run dev`로 `/`가 어두운 바탕·크림 글자로 뜨는지 확인.
- [ ] **Step 6: 커밋** `web/` 전체(단 `.env.local` 제외) — "웹 뼈대와 디자인 토큰, 업로드 파일 검사…"

---

### Task 2: Supabase 스키마, 크레딧 RPC, RLS, Storage 정책과 anon 검증 스크립트

**Files:**
- Create: `supabase/config.toml` (`npx supabase init`, 저장소 루트)
- Create: `supabase/migrations/<timestamp>_init_schema.sql`
- Create: `web/scripts/verify-rls.mjs`
- Modify: `web/package.json` (`"verify:rls": "node --env-file=.env.local scripts/verify-rls.mjs"`)

**Interfaces:**
- Produces (DB, 이후 모든 Task와 3단계 워커가 씀):
  - `profiles(id uuid pk → auth.users on delete cascade, credits int not null default 0 check (credits >= 0), created_at timestamptz default now())`
  - `credit_ledger(id bigint identity pk, user_id uuid → auth.users on delete cascade, delta int not null, reason text not null check (reason in ('signup_bonus','job_charge','job_refund','purchase')), job_id uuid null, created_at timestamptz default now())`
  - `jobs(id uuid pk, user_id uuid → auth.users on delete cascade, status text not null default 'queued' check (status in ('queued','processing','done','failed')), original_name text not null, input_path text not null, output_paths jsonb, report jsonb, error text, created_at timestamptz default now(), started_at timestamptz, finished_at timestamptz, expires_at timestamptz not null default now() + interval '24 hours')`, 인덱스 `(status, created_at)`
  - 트리거 `on_auth_user_created` (after insert on `auth.users`, security definer 함수 `handle_new_user`): `profiles`에 credits 2, `credit_ledger`에 `(+2, 'signup_bonus')`
  - RPC `create_job(p_job_id uuid, p_input_path text, p_original_name text) returns uuid` — security definer, `set search_path = ''`. `auth.uid()` 없으면 예외. `p_input_path`가 `auth.uid() || '/' || p_job_id || '/input.'`로 시작하지 않으면 예외 `'invalid_path'`. `profiles`를 `for update`로 잠그고 credits < 1이면 예외 `'no_credits'`. 차감, ledger `(-1,'job_charge',p_job_id)`, jobs insert. 같은 `p_job_id` 두 번이면 pk 충돌로 전체 롤백(차감도 취소).
  - RLS: 세 테이블 모두 enable. `select`만 `user_id = auth.uid()`(profiles는 `id = auth.uid()`). insert/update/delete 정책 없음. `create_job` 실행 권한은 `authenticated`에만 (`revoke execute ... from public, anon`).
  - Storage: 버킷 `uploads`(private, `file_size_limit` 52428800), `results`(private). `storage.objects` 정책: `uploads`는 authenticated가 `(storage.foldername(name))[1] = auth.uid()::text`일 때 insert·select·delete. `results`는 같은 조건으로 select만 (쓰기는 3단계 워커가 service role로).

- [ ] **Step 1: 검증 스크립트 먼저 작성** `web/scripts/verify-rls.mjs`. service role 클라이언트로 `admin.createUser`(email `rls-a-<랜덤>@example.com`/`rls-b-…`, `email_confirm: true`) 두 명을 만들고, 각자 anon 키 클라이언트로 `signInWithPassword`. 마지막에 `finally`로 두 사용자 삭제. 확인 항목을 하나씩 출력하고 하나라도 틀리면 `process.exit(1)`:
  1. A의 `profiles.credits === 2`, A의 `credit_ledger`에 `signup_bonus +2` 1행
  2. A가 `uploads/<A>/<jobId>/input.mp3`에 작은 바이트 업로드 성공 → `create_job` 성공 → `jobs` 1행 `queued`, credits 1
  3. A가 같은 `jobId`로 `create_job` 다시 → 오류, credits 여전히 1
  4. A가 `input_path`를 `<B>/<jobId2>/input.mp3`로 `create_job` → 오류 `invalid_path`
  5. B가 `jobs`, `credit_ledger` 조회 → A의 행 0개; B가 A의 업로드 파일 `download` → 실패; B가 `uploads/<A>/x/input.mp3`에 업로드 → 실패
  6. A가 `profiles.update({credits: 99})` → 반영 안 됨(재조회 시 1); `jobs.insert` 직접 → 실패
  7. 로그인 안 한 anon 클라이언트: `jobs`·`profiles` 조회 0행, `create_job` → 오류
  8. A가 두 번째 작업 성공(credits 0) → 세 번째 `create_job` → 오류 `no_credits`, credits 0
- [ ] **Step 2:** `cd web && npm run verify:rls` → FAIL (테이블 없음)
- [ ] **Step 3:** 저장소 루트에서 `npx supabase init`, `npx supabase link --project-ref mlsdwlotrsvzzlqsgivl` (DB 비밀번호 필요 — 대표에게 받거나 대표가 직접 실행), `npx supabase migration new init_schema`로 파일을 만들고 위 Interfaces대로 SQL 작성.
- [ ] **Step 4:** `npx supabase db push` → 적용 성공
- [ ] **Step 5:** `npm run verify:rls` → 8개 모두 통과
- [ ] **Step 6: 커밋** `supabase/`(단 `.temp/`·`.branches/` 등 CLI가 만든 로컬 상태는 `supabase/.gitignore` 확인 후 제외), `web/scripts/verify-rls.mjs`, `web/package.json`

---

### Task 3: Supabase 클라이언트와 Google 로그인, 보호된 /app

**Files:**
- Create: `web/src/lib/supabase/client.ts`, `web/src/lib/supabase/server.ts`
- Create: `web/src/proxy.ts` (Next 16. 설치 버전이 15면 `middleware.ts`) — 세션 쿠키 갱신, `/app`으로 시작하는 경로에 로그인 없으면 `/login?next=<경로>`로
- Create: `web/src/app/login/page.tsx` ("Google로 계속하기" 버튼, `signInWithOAuth({ provider: "google", options: { redirectTo: `${origin}/auth/callback?next=...` } })`)
- Create: `web/src/app/auth/callback/route.ts` (`exchangeCodeForSession(code)` 후 `safeNextPath(next)`로 이동, 실패 시 `/login?error=1`)
- Create: `web/src/app/app/page.tsx` (서버 컴포넌트: 이메일, 남은 크레딧 "무료로 N곡 남았습니다", 로그아웃 버튼)
- Create: `web/src/lib/safe-next.ts`
- Test: `web/src/lib/safe-next.test.ts`

**Interfaces:**
- Consumes: Task 2 `profiles`
- Produces: `createClient()`(브라우저용, `client.ts`), `createServerClient()`를 감싼 `async createClient()`(서버용, `server.ts`) — 둘 다 `@supabase/ssr` 사용. `safeNextPath(next: string | null): string`

- [ ] **Step 1: 실패하는 테스트**
  ```ts
  expect(safeNextPath(null)).toBe("/app");
  expect(safeNextPath("/app")).toBe("/app");
  expect(safeNextPath("/app?x=1")).toBe("/app?x=1");
  expect(safeNextPath("https://evil.com")).toBe("/app");
  expect(safeNextPath("//evil.com")).toBe("/app");
  expect(safeNextPath("/\\evil.com")).toBe("/app");
  expect(safeNextPath("app")).toBe("/app");
  ```
- [ ] **Step 2:** `npm test` → FAIL
- [ ] **Step 3:** 구현. 규칙: `/`로 시작하고 두 번째 글자가 `/`나 `\`가 아니어야 통과. 나머지 파일은 설치된 `@supabase/ssr`의 Next.js App Router 안내(쿠키 `getAll/setAll`)를 따른다. 서버에서 사용자 확인은 `getUser()`(또는 설치 버전이 권하는 `getClaims()`)로 하고 `getSession()`을 믿지 않는다.
- [ ] **Step 4:** `npm test` PASS, `npm run build` 성공
- [ ] **Step 5: 수동 확인** `npm run dev` → `/app` 접속 시 `/login`으로 감 → Google 로그인 → `/app`에 "무료로 2곡 남았습니다" → 로그아웃 후 `/app` 다시 막힘. (대표 Google 계정으로 대표가 확인하거나, Chrome 확장으로 확인)
- [ ] **Step 6: 커밋**

---

### Task 4: 업로드와 작업 목록

**Files:**
- Create: `web/src/lib/start-job.ts`
- Test: `web/src/lib/start-job.test.ts`
- Create: `web/src/app/app/upload-form.tsx` (클라이언트 컴포넌트), `web/src/app/app/job-list.tsx`
- Modify: `web/src/app/app/page.tsx` (업로드 폼 + 작업 목록 + 라이브 음원 안내 문구)

**Interfaces:**
- Consumes: Task 1 `checkAudioFile`, `buildInputPath`; Task 2 `create_job`, 버킷 `uploads`; Task 3 브라우저 `createClient()`
- Produces:
  ```ts
  type StartJobDeps = {
    userId: string;
    newId: () => string;                                     // 기본 crypto.randomUUID
    upload: (path: string, file: File) => Promise<{ error: { message: string } | null }>;
    remove: (path: string) => Promise<unknown>;
    createJob: (jobId: string, inputPath: string, originalName: string) =>
      Promise<{ error: { message: string } | null }>;
  };
  type StartJobResult = { ok: true; jobId: string } | { ok: false; message: string };
  startJob(file: File, deps: StartJobDeps): Promise<StartJobResult>
  ```
  순서: `checkAudioFile` 실패면 업로드 안 하고 그 `reason` 반환 → 업로드 실패면 `"업로드에 실패했습니다. 다시 시도해 주세요."` → `createJob` 실패면 `remove(path)` 후, 오류 메시지에 `no_credits`가 들어 있으면 `"무료 사용 횟수를 다 썼습니다."`, 아니면 `"작업을 만들지 못했습니다. 다시 시도해 주세요."`.

- [ ] **Step 1: 실패하는 테스트** (deps는 `vi.fn()` 가짜)
  - 정상: `new File([..], "#13 낡은 침대.mp3")`, `newId → "j1"`, `userId "u1"` → `upload`가 `("u1/j1/input.mp3", file)`로 1회, `createJob`이 `("j1","u1/j1/input.mp3","#13 낡은 침대.mp3")`로 1회, 결과 `{ ok: true, jobId: "j1" }`, `remove` 0회
  - `.ogg` 파일 → `upload` 0회, `{ ok:false, message:"mp3, wav, flac, m4a 파일만 올릴 수 있습니다." }`
  - `createJob`이 `{ error: { message: 'no_credits' } }` → `remove("u1/j1/input.mp3")` 1회, 메시지 `"무료 사용 횟수를 다 썼습니다."`
  - `upload` 오류 → `createJob` 0회, 메시지 `"업로드에 실패했습니다. 다시 시도해 주세요."`
- [ ] **Step 2:** `npm test` → FAIL
- [ ] **Step 3:** `start-job.ts` 구현. `upload-form.tsx`: 파일 선택 + "MR 만들기" 버튼, 진행 중에는 버튼 비활성·"올리는 중…", 크레딧 0이면 처음부터 비활성과 "무료 사용 횟수를 다 썼습니다." 표시, 성공하면 `router.refresh()`. deps는 `supabase.storage.from("uploads").upload(path, file, { contentType: file.type || "application/octet-stream", upsert: false })`, `.remove([path])`, `supabase.rpc("create_job", { p_job_id, p_input_path, p_original_name })`로 묶는다. `job-list.tsx`: 서버에서 `jobs`를 `created_at desc`로 읽어 원래 파일 이름·상태(`queued`→"처리 대기 중", `processing`→"처리 중", `done`→"완료", `failed`→"실패")·올린 시각 표시. 안내 문구(업로드 폼 아래): "라이브 음원은 일부 구간이 끊겨 들릴 수 있습니다." / "본인이 사용 권한을 가진 음원만 올려 주세요. 올린 파일과 결과는 24시간 뒤 삭제됩니다."
- [ ] **Step 4:** `npm test` PASS, `npm run build` 성공, `npm run verify:rls` 여전히 통과
- [ ] **Step 5: 수동 확인** 로그인 → 작은 mp3 올림 → 목록에 "처리 대기 중", 크레딧 1 → Supabase 대시보드 Storage에 `uploads/<uid>/<jobId>/input.mp3`
- [ ] **Step 6: 커밋**

---

### Task 5: Vercel 배포와 배포 URL에서 확인

**Files:** 없음 (설정만). 필요하면 `web/README.md`에 환경 변수 목록만.

- [ ] **Step 1:** Vercel 프로젝트 생성 — Root Directory `web`, GitHub `MS-Won/AI_Stem` 연결(대표 계정 필요), 환경 변수 `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`만 넣는다 (service role 키는 넣지 않는다 — 웹에서 쓰지 않음).
- [ ] **Step 2:** 배포 성공 URL을 Supabase Redirect URLs에 `https://<배포 도메인>/**`로 추가, Site URL을 배포 URL로 바꾼다.
- [ ] **Step 3: 배포 URL 확인** Google 로그인 → `/app`에 크레딧 표시 → mp3 업로드 → "처리 대기 중". 대표 계정으로 하나 만든 테스트 작업은 대시보드에서 지워도 된다.
- [ ] **Step 4:** `docs/STATE.md`, `todo.md`(2단계 체크, 배포 URL 기록) 갱신, 커밋, push.

---

## 2단계 완료 기준
배포 URL에서 Google 로그인 → 업로드 → `jobs`에 `queued` 1행, 크레딧 1 차감. `npm test`, `npm run build`, `npm run verify:rls` 모두 통과. 3단계 워커는 `jobs`의 `queued`를 service role로 읽어 처리하면 된다.
