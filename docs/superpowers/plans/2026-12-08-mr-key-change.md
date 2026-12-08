# MR 키 조절 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 결과 화면에서 MR을 −6 ~ +6 반음으로 바꾼 MP3를 요청해 받는다. 대표 승인 2026-12-08(「마치 오늘처럼」 −1·−2키 샘플 청취 후 "좋다, 기능 추가하자").

**Architecture:** 웹은 `request_key_change(job, n)` RPC로 요청 행(`key_requests`)을 만든다. 같은 (잡, 반음) 행은 하나뿐이라 이미 `done`이면 바로 파일 경로를 돌려준다(캐시). 워커는 **MR 잡 루프와 따로 도는 스레드**에서 5초마다 `claim_next_key_request()`로 요청을 가져와 `mr_restored.wav`(없으면 FLAC, 그것도 없으면 MP3)를 내려받고, ffmpeg rubberband로 키를 바꿔 `results/{uid}/{job}/mr_key_{p|m}{n}.mp3`에 올린 뒤 `complete_key_request`. 화면은 3초마다 행 상태를 읽어 진행 중/실패/받기를 보인다.

**Tech Stack:** ffmpeg 9 `rubberband` 필터(CPU), Supabase(Postgres 마이그레이션·RPC·RLS), Next.js 16 + Vitest, Python 3.12 pytest.

## 결정과 근거 (기획실 요구사항과 다른 점 포함)
- **처리 순서 → 별도 스레드.** 요구는 "키 요청은 분리 잡보다 먼저". 같은 루프에서 먼저 처리해도 이미 돌고 있는 MR 잡(약 10분)이 끝날 때까지 키 요청이 기다린다. 키 변환은 CPU 15초, MR 잡은 GPU 위주라 따로 돌려도 서로 크게 방해하지 않는다. 스레드는 자기 `SupabaseJobStore`(HTTP 클라이언트)를 따로 쓴다.
- **파일 이름 `mr_key_p2.mp3` / `mr_key_m2.mp3`.** 요구는 `mr_key_+2.mp3`. `+`는 URL 쿼리·폼 인코딩에서 공백으로 바뀔 수 있어 서명 URL·저장소 키에서 사고가 날 수 있다. 사용자에게 보이는 받기 파일 이름은 `곡 (MR +2키).mp3`처럼 부호를 그대로 쓴다.
- **원본:** 저장소의 `output_paths.mr_restored_wav`. 긴 곡은 WAV 대신 FLAC만 있고(50MB 한도), 아주 긴 곡은 무손실이 없으므로 FLAC → MP3 순으로 대체한다.
- **0키 요청은 거절**(원키는 이미 있는 MR 받기를 쓴다). 반음은 `int` 인자 + `between -6 and 6` 검사로 정수만.
- **실패 행은 다시 요청하면 다시 대기열로.** 처리 중 10분 넘게 멈춘 요청(워커 꺼짐)은 다음 claim 때 실패로 돌려 사용자가 다시 누를 수 있게 한다. 만료·삭제·완료 아닌 잡의 대기 요청도 claim 때 실패 처리.
- **정리:** 잡 파일 삭제(워커 `delete_files`, Edge Function `cleanup-expired`)는 `results/{uid}/{job}/` 폴더 목록을 통째로 지우므로 키 파일도 함께 지워진다(코드 확인). `key_requests` 행은 `jobs` 삭제(1년 정리) 때 cascade. 화면은 잡이 만료면 키 영역을 보이지 않는다.
- **워커 재시작 전:** 요청은 `queued`로 남고 화면은 "대기 중"을 보인다. 웹은 깨지지 않는다.
- **유료 후보:** Beta 동안 무료·무제한. 결제 도입 시 유료 기능 후보(코드 주석·이 문서).
- **라이선스:** rubberband는 GPL(또는 상용 라이선스) 라이브러리다. ffmpeg 빌드(gyan.dev full, GPL)에 들어 있고 우리 서버(대표 PC 워커) 안에서만 실행하며 배포하지 않으므로 GPL 배포 의무는 생기지 않는다고 본다. 워커를 남에게 배포하거나 앱에 넣게 되면 다시 검토.
- **범위 밖:** Stem 트랙 키 조절, 템포 조절, 미리 듣기 외 플레이어 통합.

## Global Constraints
- 출력 MP3 320kbps 44.1kHz, 피크 −1 dBFS 이하(`alimiter=limit=0.89`, 10^(−1/20)≈0.891).
- 템포·길이 유지(rubberband pitch만).
- 외부 도구에는 ASCII 임시 이름(`src.wav`, `out.mp3`). 원래 파일 이름을 로그에 남기지 않는다.
- GPU 쓰지 않음.
- 마이그레이션은 추가만(기존 열·정책·함수 변경/삭제 없음).

---

### Task 1: 키 변환 함수 (`engine/src/mrengine/keyshift.py`)
- Produces: `KEY_MIN=-6`, `KEY_MAX=6`, `validate_semitones(n) -> int`(정수·범위·0 아님, 아니면 `ValueError`), `key_file_name(n) -> str`(`mr_key_p2.mp3`), `ffmpeg_args(src, dst, n) -> list[str]`, `shift_key(src, dst, n, run=subprocess.run)`.
- [ ] 테스트 `tests/test_keyshift.py`: 범위·정수·0 거절, 파일 이름, 인자에 `rubberband=pitch=2**(n/12)`·`alimiter`·`320k`·`44100`, 실제 ffmpeg로 1초 440Hz 사인 −2 → 약 392Hz, 길이 유지, 피크 ≤ −1 dBFS(rubberband 없으면 skip).
- [ ] FAIL 확인 → 구현 → PASS → 커밋.

### Task 2: DB (`supabase/migrations/20261208120000_key_change.sql`)
- 표 `key_requests(id, job_id→jobs cascade, user_id, semitones check −6..6 ≠0, status queued|processing|done|failed, output_path, error, created_at, started_at, finished_at, unique(job_id, semitones))`, RLS 본인 읽기만.
- RPC: `request_key_change(uuid,int)`(authenticated, 본인·done·미만료 잡만), `claim_next_key_request()`/`complete_key_request(bigint,text)`/`fail_key_request(bigint,text)`(service_role만), `admin_key_requests()`(관리자만, 최근 7일 요청·완료·실패 수).
- [ ] `web/scripts/verify-key.mjs`: 워커가 켜져 있어도 안전한 검증(임시 사용자·가짜 done 잡, 본인만, 범위, anon 거절, 캐시, 워커 RPC 거절, service role claim→complete 흐름, 정리). `npm run verify:key`.
- [ ] `npx.cmd supabase db push --remote --dry-run` → 적용 → verify-key 통과 → 커밋.

### Task 3: 워커 (`engine/src/mrengine/worker/keys.py`, `supabase_store.py`, `main.py`)
- Produces: `KeyRequest(id, job_id, user_id, semitones, source_path)`, `process_key_one(store, tmp_root, shift=shift_key) -> int | None`, `run_key_loop(store, tmp_root, *, poll_s=5, max_iterations=None, sleep)`. `SupabaseJobStore`에 `claim_key_request`, `complete_key_request`, `fail_key_request`, `download_result`. `main()`이 데몬 스레드로 `run_key_loop` 시작.
- [ ] 테스트 `tests/test_worker_keys.py`(가짜 저장소): 성공 시 `{uid}/{job}/mr_key_m2.mp3`로 올리고 complete, 원본 확장자 유지(`src.flac`), 변환 실패 → fail(작업 폴더 삭제), 업로드 실패 → fail, 빈 대기열 → None, 루프는 오류를 견디고 놀 때만 잔다, 잘못된 반음(DB를 우회한 값) → fail.
- [ ] FAIL → 구현 → `pytest -m "not gpu"` PASS → 커밋.

### Task 4: 웹 (`web/src/lib/key-change.ts`, `app/app/jobs/[id]/key-change.tsx`, `page.tsx`, `dict.ts`, `admin/page.tsx`)
- Produces: `KEY_OPTIONS`(−6..6), `clampKey`, `keyLabel(n, lang)`, `keyDownloadName(original, n, lang)`, `keyRowState(row, now)`(`none|waiting|working|done|failed|stalled` — 3분 넘게 queued면 stalled 안내).
- 화면: MR 받기 영역 아래 "키 바꾸기" — [−] 값 [+] 큰 버튼(44px 이상), "이 키로 만들기", 진행 중 문구, 완료 시 미리 듣기 `<audio>` + "받기", 실패 시 다시 시도. ko·en.
- 관리 화면: "최근 7일 키 변환 N회(완료 D·실패 F)".
- [ ] 테스트 `src/lib/key-change.test.ts`, `dict.test.ts`(ko·en 키 동일은 기존 테스트가 잡음) → FAIL → 구현 → `vitest`·`tsc`·`lint`·`build` → 커밋.

### Task 5: 배포·기록
- [ ] push(Vercel 자동 배포). 워커 재시작은 대표가(기획실 요청). 재시작 뒤 테스트 잡 `f5d5a0d5-…`로 −2 요청 → 완료 확인.
- [ ] STATE.md·todo.md 갱신.
