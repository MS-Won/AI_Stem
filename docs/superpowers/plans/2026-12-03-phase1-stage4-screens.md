# Phase 1 4단계: 화면 구현 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 사용자가 웹에서 곡을 끌어다 놓아 올리고, 처리 진행을 보고, 결과 화면에서 일반 분리와 복구본을 A/B로 들어 보고 내려받을 수 있다.

**Architecture:** 화면 로직 중 판단이 들어가는 부분(진행률 추정, 워커 꺼짐 판단, 다운로드 목록, 구간 표시 위치, 파형 축약)은 `web/src/lib/job-view.ts`의 순수 함수로 두고 Vitest로 고정한다. 화면은 Next.js App Router 서버 컴포넌트가 Supabase(사용자 세션, RLS)에서 읽고, 재생·드래그·주기적 새로고침만 클라이언트 컴포넌트가 맡는다. 결과 파일은 사용자 세션으로 만든 서명 URL로 재생·다운로드한다.

**Tech Stack:** Next.js 16.4 App Router, React 19.3, Tailwind 4.3(토큰은 `globals.css`), Supabase JS(@supabase/ssr), Vitest 5, Web Audio API(`decodeAudioData`).

**Spec:** 시안 v1 `docs/company/design/2026-11-26-mvp-screens.md`(캔버스 https://claude.ai/artifact/JSDiEDMHQc1eeU4vYzCJ7y 의 Upload·Result 보드), 카피 `docs/company/design/2026-11-29-landing-repositioning.md` §3·§7, 제품 설계 `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md` §6, 운영 설계 §8의 4번.

## 우선순위 (감사 R1, 2026-12-03)
- 실행 순서: Task 1 → Task 2 → **Task 4(결과 화면)** → Task 3(작업 화면) → Task 5. 필수는 결과 재생·다운로드·워커 꺼짐 표시·모델 크레딧.
- 드래그 업로드(Task 3의 드롭)는 필수가 12-07까지 끝났을 때만. 늦으면 클릭 업로드만 시안 모양으로. 12-08부터는 QA만.
- 엔진 코드는 건드리지 않는다(12-10 QA 통과 전).

## Global Constraints
- 브랜치 `phase1-stage4-screens` (main에서). 시작 시 `git fetch` 후 `main..origin/main` 확인.
- 색·글꼴은 `globals.css` 토큰만(`bg surface line text text-sub accent on-accent ink ink-dim ink-dimmer wave-plain wave-plain-2`). 하드코딩 hex 금지(파형 그리기 제외: 토큰 값을 CSS 변수로 읽는다).
- 문구는 한국어, 시안·카피 문서의 문장을 그대로 쓴다. 느낌표·과장 없음.
- 결과 파일은 `results` 버킷, 경로는 `jobs.output_paths`의 값. 키: `mr_restored_mp3`, `mr_baseline_mp3`, `report`, 그리고 `mr_restored_wav` 또는 `mr_restored_flac` 또는 둘 다 없음(`report.lossless_omitted`).
- 워커는 처리 중 생존 신호를 보내지 않는다: **`worker_status.last_seen`이 15분 넘게 지났고 대기 작업이 있을 때만** "처리 서버가 쉬는 중"을 보여 준다.
- 처리 시간 기준(실측, RTX 3060): 곡 길이 × 약 2.3배, 길이를 모르면 9분.
- 모바일 폭(390px)에서 가로 스크롤 없음. 터치 대상 44px 이상. 아이콘 버튼은 `aria-label`.
- service role 키는 웹에 쓰지 않는다.
- 랜딩 A/B 데모는 이번 범위에서 뺀다(공개 사이트에 상용곡 음원을 올리는 저작권 문제. 대표 결정 대상으로 보고).

## Review Focus
1. **결과 파일이 이미 지워짐(24시간 지남)** → 결과 화면이 깨지지 않고 "파일이 삭제되었습니다"를 보여 준다 (Task 4 `resultState` 테스트).
2. **무손실 파일이 없음(긴 곡) 또는 FLAC** → 다운로드 버튼이 있는 것만 정확히 나온다 (Task 1 `resultDownloads` 테스트).
3. **남의 작업 id로 결과 주소 접근** → RLS로 0행 → 404 (Task 4 Step에서 확인).
4. **드래그로 여러 파일·폴더·허용 안 되는 형식을 놓음** → 첫 파일만, 형식이 틀리면 기존 `checkAudioFile` 문구 (Task 3 `pickDroppedFile` 테스트).
5. **처리 중 화면을 열어 둔 채 오래 있음** → 10초마다 새로고침하다가 모든 작업이 끝나면 멈춘다 (Task 3 `shouldPoll` 테스트).

---

### Task 1: 화면 판단 함수 (`job-view.ts`)

**Files:**
- Create: `web/src/lib/job-view.ts`
- Test: `web/src/lib/job-view.test.ts`

**Interfaces (Produces):**
```ts
export type JobStatus = "queued" | "processing" | "done" | "failed";
export type Report = { duration_s: number; sections: { start_s: number; end_s: number; kind: "choir" | "lead" }[];
  residual_spans: { start_s: number; end_s: number }[]; timings_s: Record<string, number>; lossless_omitted?: boolean };
export const WORKER_ASLEEP_MS = 15 * 60_000;
export const DEFAULT_PROCESS_S = 9 * 60;
export function isWorkerAsleep(lastSeenIso: string | null, now: Date): boolean;
export type Progress = { fraction: number; step: 0 | 1 | 2 | 3 | 4; remainingMin: number };   // step: 0 대기 1 보컬 분리 2 합창 구간 복구 3 남은 보컬 점검 4 완료
export function estimateProgress(status: JobStatus, startedAtIso: string | null, now: Date, expectedS?: number): Progress;
export type Download = { key: string; label: string; primary: boolean };
export function resultDownloads(outputPaths: Record<string, string>): Download[];
export function choirZones(report: Report): { leftPct: number; widthPct: number }[];
export function residualMarks(report: Report): { leftPct: number }[];
export function processingMinutes(report: Report): number;        // timings 합 / 60, 소수 첫째 자리 반올림
export function downsamplePeaks(samples: Float32Array, bars: number): number[];  // 각 구간 최대 |x|, 0~1로 정규화
```
- `estimateProgress`: queued → `{fraction:0, step:0, remainingMin: ceil(expected/60)}`. processing → `f = min(elapsed/expected, 0.95)`, step = f<0.5 ? 1 : f<0.6 ? 2 : 3 (실측: 분리 55%, 복구·음량 3%, 잔여 스캔 42%), remainingMin = max(1, ceil((expected-elapsed)/60)). done → `{1, 4, 0}`. failed → `{0, 0, 0}`.
- `resultDownloads` 순서와 라벨: `mr_restored_wav` → "복구 MR · WAV"(primary) / `mr_restored_flac` → "복구 MR · FLAC"(primary) / `mr_restored_mp3` → "복구 MR · MP3 320k"(무손실이 없으면 primary) / `mr_baseline_mp3` → "일반 분리 MR · MP3". `report`는 넣지 않는다.

- [ ] **Step 1: 실패하는 테스트** (`job-view.test.ts`)
  - `isWorkerAsleep`: null → true. 14분 전 → false. 16분 전 → true.
  - `estimateProgress`: queued → step 0, remainingMin 9. processing, 시작 1분 전, expected 600 → step 1, remainingMin 9. 시작 5.5분 전 → step 2. 9분 전 → step 3. 20분 전 → fraction 0.95, remainingMin 1. done → step 4.
  - `resultDownloads`: wav+mp3+baseline → 라벨 3개, 첫째가 WAV이고 primary. flac → "복구 MR · FLAC". 무손실 없음 → 첫째 "복구 MR · MP3 320k" primary. `report` 키는 결과에 없음.
  - `choirZones`: duration 100, choir 10~30, lead 40~50 → `[{leftPct:10, widthPct:20}]`. duration 0 → [].
  - `residualMarks`: 25~27 → leftPct 26(가운데).
  - `processingMinutes`: timings 합 460초 → 7.7.
  - `downsamplePeaks`: [0, .5, -1, .25] 2개 → [0.5, 1]. 무음 → 0 배열(0으로 나누지 않음).
- [ ] **Step 2:** `npm.cmd test -- job-view` → FAIL(모듈 없음).
- [ ] **Step 3:** 구현.
- [ ] **Step 4:** `npm.cmd test` → 전부 PASS.
- [ ] **Step 5:** 커밋.

---

### Task 2: 대기 순서 RPC

**Files:**
- Create: `supabase/migrations/<타임스탬프>_queue_position.sql`
- Modify: `web/scripts/verify-rls.mjs` (검사 16)

**Interfaces (Produces):** `queue_position(p_job_id uuid) returns int` — 호출자 본인의 `queued` 작업이면 그보다 먼저 만들어진 `queued`·`processing` 작업 수 + 1(자기 앞에 몇 개). 본인 작업이 아니거나 queued가 아니면 null. `security definer`, `set search_path=''`, `authenticated`만 실행.

- [ ] **Step 1:** verify-rls 16 추가: A의 작업 2개를 만든 뒤 두 번째의 `queue_position` = 2, 첫 번째 = 1. B가 A의 작업으로 부르면 null. anon 호출은 거절.
- [ ] **Step 2:** 워커를 끄고 1분 뒤 `npm.cmd run verify:rls` → 16 FAIL.
- [ ] **Step 3:** 마이그레이션 → `npx.cmd supabase db push --remote --yes`.
- [ ] **Step 4:** verify:rls 전부 PASS. 워커 다시 켬.
- [ ] **Step 5:** 커밋.

---

### Task 3: 작업 화면 `/app` (드래그 업로드 + 진행 카드)

**Files:**
- Create: `web/src/app/app/drop-zone.tsx` (클라이언트, 기존 `upload-form.tsx` 대체), `web/src/app/app/job-cards.tsx`(기존 `job-list.tsx` 대체), `web/src/app/app/auto-refresh.tsx`(클라이언트), `web/src/components/SiteHeader.tsx`, `web/src/components/ModelCredits.tsx`
- Modify: `web/src/app/app/page.tsx`, `web/src/lib/job-view.ts` (+ `pickDroppedFile`, `shouldPoll`)
- Delete: `web/src/app/app/upload-form.tsx`, `web/src/app/app/job-list.tsx`
- Test: `web/src/lib/job-view.test.ts`

**Interfaces:**
- Consumes: Task 1 전부, Task 2 `queue_position`, 기존 `startJob`, `checkAudioFile`.
- Produces: `pickDroppedFile(files: ArrayLike<File>): File | null`(첫 파일, 없으면 null), `shouldPoll(statuses: JobStatus[]): boolean`(queued/processing이 하나라도 있으면 true).
- 화면(시안 Upload 보드 그대로): `SiteHeader`(로고 → `/`, "남은 곡 N" 알약, 로그아웃) / 제목 "MR 만들기" / 드롭존 "곡을 끌어다 놓거나 눌러서 고르세요", "MP3 · WAV · FLAC · M4A — 최대 50MB", 끌어다 놓는 동안 테두리 강조색 / 라이브·권리 안내 문장(시안 그대로) / "진행 중" 카드: 곡 이름, 진행 막대, 단계 5개(대기·보컬 분리·합창 구간 복구·남은 보컬 점검·완료), queued면 "대기 N번째 · 예상 약 M분", 워커가 쉬는 중이면 시안의 "처리 서버가 잠시 쉬는 중이면…" 문장 / 완료 카드: "완료 · 결과 보기" → `/app/jobs/{id}` / 실패 카드: `jobs.error` 문구 + "크레딧은 돌려드렸습니다"는 문구에 이미 있음.
- `AutoRefresh`: `shouldPoll`이 true일 때만 10초마다 `router.refresh()`.
- `ModelCredits`: 페이지 아래 작은 글씨 "분리 모델: Ultimate Vocal Remover(UVR) 커뮤니티 모델, Demucs(Meta). 감사합니다." — `/app`, 결과 화면, 랜딩에 둔다.

- [ ] **Step 1:** 테스트 추가: `pickDroppedFile([])` → null, `[a,b]` → a. `shouldPoll(["done","failed"])` → false, `["done","queued"]` → true.
- [ ] **Step 2:** FAIL 확인.
- [ ] **Step 3:** 함수 구현 → PASS. 이어서 컴포넌트를 만들고 `page.tsx`를 시안대로 바꾼다. 업로드 경로는 기존 `startJob` 그대로(드롭과 클릭이 같은 함수를 부른다).
- [ ] **Step 4:** `npm.cmd test`, `npm.cmd run build` PASS. 개발 서버에서 `/app`이 200이고, `engine/scripts/enqueue_test.py`로 넣은 작업(테스트 계정)이 아닌 대표 계정 화면은 대표 확인 단계(Task 5)에서 본다.
- [ ] **Step 5:** 커밋.

---

### Task 4: 결과 화면 `/app/jobs/[id]` (A/B 플레이어)

**Files:**
- Create: `web/src/app/app/jobs/[id]/page.tsx`, `web/src/app/app/jobs/[id]/ab-player.tsx`(클라이언트)
- Modify: `web/src/lib/job-view.ts` (+ `resultState`)
- Test: `web/src/lib/job-view.test.ts`

**Interfaces:**
- Produces: `resultState(job: { status: JobStatus; files_deleted_at: string | null; expires_at: string }, now: Date): "ready" | "deleted" | "not_done"` (지운 시각이 있거나 만료가 지났으면 deleted).
- 서버 페이지: RLS 세션으로 `jobs`를 id로 읽음(없으면 `notFound()`). `report.json`은 `jobs.report` 컬럼을 쓴다(파일을 받지 않음). ready면 `output_paths`의 mp3 2개와 다운로드 대상마다 `createSignedUrl(path, 3600, { download: <원래 이름 기반 파일 이름> })`(재생용은 download 옵션 없이). 다운로드 파일 이름: `"{원래 이름에서 확장자 뺀 것} (MR).{ext}"`, baseline은 `"(일반 분리 MR)"`.
- `ABPlayer` props: `{ restoredUrl, baselineUrl, zones, marks, durationS }`. 오디오 요소 2개를 같은 시각으로 맞춰 두고 토글은 음소거만 바꾼다(끊김 없는 A/B). 재생/일시정지 버튼, `mm:ss / mm:ss`, 파형은 복구본 mp3를 `fetch` → `decodeAudioData` → `downsamplePeaks(첫 채널, 120)`; 디코드 전에는 평평한 자리표시 막대. 파형을 누르면 그 위치로 이동. 합창 구간 띠·잔여 보컬 표시와 범례는 시안대로. 토글 라벨 "일반 분리" / "MS Audio 복구", 기본은 복구.
- 시안의 숫자 3칸: 합창 구간 N곳, 보컬 의심 구간 N곳, 처리 시간 N분. 위 라벨 "완료 · 24시간 뒤 자동 삭제"는 남은 시간으로: "완료 · {H}시간 뒤 자동 삭제".
- 결과 화면 설명 문장(카피 §3-3): "일반 분리는 합창 구간에서 반주가 비어 들립니다. 복구본은 그 구간의 반주를 원곡 믹스에서 다시 채웠습니다."
- `lossless_omitted`면 다운로드 아래 한 줄: "곡이 길어 무손실 파일은 제공하지 않습니다. MP3 320k를 받아 주세요."

- [ ] **Step 1:** 테스트: `resultState` — done+삭제 시각 → deleted, done+만료 지남 → deleted, done+만료 전 → ready, processing → not_done.
- [ ] **Step 2:** FAIL 확인.
- [ ] **Step 3:** 구현(함수 → 페이지 → 플레이어).
- [ ] **Step 4:** `npm.cmd test`, `npm.cmd run build` PASS. 다른 사용자 작업 id로 접속 시 404인지는 Task 5에서 테스트 계정 작업 id로 대표 계정 화면을 열어 확인한다.
- [ ] **Step 5:** 커밋.

---

### Task 5: 배포와 실제 확인

**Files:** `docs/STATE.md`, `todo.md`

- [ ] **Step 1:** 테스트·빌드 통과 확인 후 main 병합·push → Vercel 자동 배포. 배포 URL `/`, `/voice-cut`, `/app`(비로그인 → /login) 응답 확인.
- [ ] **Step 2:** 대표 확인(대표 계정, 휴대폰과 PC 중 편한 쪽): 곡을 끌어다 놓아 업로드 → 진행 카드와 대기 순서 → 완료 후 결과 화면에서 A/B 전환, 파형 누르기, 다운로드 3종. 테스트 계정 작업 id 주소를 대표 계정으로 열면 404.
- [ ] **Step 3:** STATE.md·todo.md(4단계 체크, 랜딩 A/B 데모는 대표 결정 대기) 갱신, 커밋, push.

## 4단계 완료 기준
배포 URL에서 업로드(드래그 포함) → 진행 표시 → 결과 A/B 재생·다운로드가 대표 계정으로 동작한다. 남의 결과는 404, 지워진 결과는 안내 문구. `npm test`, `npm run build`, `verify:rls` 통과.
