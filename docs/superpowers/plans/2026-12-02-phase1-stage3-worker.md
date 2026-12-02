# Phase 1 3단계: 대표 PC 워커 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 업로드된 곡이 대표 PC(RTX 3060)에서 자동으로 MR로 만들어져 `results` 버킷에 올라가고 `jobs`가 `done`이 되며, 24시간 뒤 파일이 지워진다.

**Architecture:** DB 쪽은 service role 전용 RPC 5개(가져오기·완료·실패+환불·재대기·만료 목록)와 워커 생존 신호 표 하나를 더한다. 워커는 `engine/` 안의 Python 패키지 `mrengine.worker`로, 모델을 한 번 로드한 뒤 루프를 돌며 한 번에 한 곡씩 `run_pipeline`을 실행한다. 저장소 접근은 작은 프로토콜(`JobStore`) 뒤에 두어 단위 테스트는 가짜로, 실제 실행은 supabase-py로 한다.

**Tech Stack:** Supabase(Postgres RPC, Storage), Python 3.12 + supabase-py(설치 버전의 실제 시그니처 확인), 기존 `mrengine`, Node `verify-rls.mjs`.

**Spec:** `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md` §5·§6, `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md` §8의 3번, 로드맵 `docs/company/roadmap.md`.

## Global Constraints
- 브랜치 `phase1-stage3-worker` (main에서). 세션 시작 시 `git fetch` 후 `main..origin/main` 확인.
- 워커는 대표 PC에서 돈다. 한 번에 한 곡. PC가 꺼져 있으면 작업은 `queued`로 남는다.
- 오디오 규칙(CLAUDE.md): float32 `(channels, samples)` 44100Hz, 출력 길이 = 입력 길이, 출력 채널 = 입력 채널, 최종 피크 -1 dBFS 이하, WAV 16-bit + MP3 320kbps.
- 외부 도구·임시 파일은 ASCII 이름만 쓴다(원래 파일 이름은 `jobs.original_name`에만).
- 결과 경로: `results/{user_id}/{job_id}/{파일}` (기존 `results_select_own` 정책이 첫 폴더 = 사용자 id를 요구).
- 엔진 설정: `PipelineConfig(strength=1.0, ensemble_method="avg")`, 잔여 스캔 켬 (Phase 0 추천 조합 `s1.0_avg`).
- service role 키는 `engine/.env`(git 제외, `.env*` 무시됨)에만 둔다. 웹·Vercel에는 넣지 않는다.
- 새 RPC는 `service_role`만 실행 가능. `anon`, `authenticated`는 실행 권한이 없다.
- 실패한 작업은 크레딧 1을 돌려준다(`credit_ledger.reason = 'job_refund'`).
- 사용자에게 보이는 `jobs.error`는 짧은 한국어. 자세한 내용은 워커 로그에.

## Review Focus
1. **처리 중 PC가 꺼짐** → 다시 켜면 그 작업이 `queued`로 돌아가 다시 처리된다 (Task 2 `requeue_stale_jobs` 테스트, Task 4 시작 시 호출 테스트).
2. **확장자만 맞는 깨진 파일**(mp3라는 이름의 텍스트) → `failed`, 크레딧 환불, 워커는 다음 작업으로 계속 (Task 4 `test_process_one_engine_error_fails_and_refunds`, Task 3 ffmpeg 오류 메시지).
3. **WAV 결과가 Supabase 무료 업로드 한도(파일당 50MB)를 넘음** (5분 스테레오 16-bit ≈ 53MB) → WAV 대신 같은 내용의 FLAC을 올린다 (Task 4 `test_upload_large_wav_as_flac`). **대표 확인 필요: 아래 '대표 결정'.**
4. **네트워크 끊김**(가져오기·생존 신호 중) → 워커 프로세스가 죽지 않고 잠시 뒤 다시 시도 (Task 5 `test_loop_survives_store_error`).
5. **처리 중 사용자가 탈퇴해 jobs 행이 사라짐** → `complete_job`/`fail_job`은 오류 없이 아무것도 안 하고, 워커는 계속 (Task 2 테스트).

## 대표 결정 (계획 승인 시 함께)
- **D1 모델 라이선스 (Task 1):** BS-RoFormer(viperx 1297)와 htdemucs_ft 가중치 모두 공식 라이선스 표기가 없다. 2차 출처에 MIT라는 말과 CC BY-NC(비상업)라는 말이 섞여 있다. 기획실 추천: **무료 Beta는 현재 모델 그대로**(비상업 성격). **결제 시작 전(Phase 2)에 확정**하고, 안 되면 상업 가능 모델로 바꿔 재청취한다.
- **D2 큰 WAV:** 50MB를 넘으면 WAV 대신 FLAC(무손실, 같은 소리)을 제공한다. 기획실 추천: 예. 대안은 Supabase Pro($25/월)로 한도를 늘리는 것.

---

### Task 1: 모델 라이선스 조사 기록

**Files:**
- Modify: `engine/MODELS.md` (라이선스 칸과 새 절 "## 상업 이용 판단 (2026-12-02)")
- Modify: `docs/company/decisions.md` (D1 결과 한 줄)

- [ ] **Step 1:** 1차 출처만 확인한다. 각 모델의 원 배포처 저장소 LICENSE와 모델 카드: `facebookresearch/demucs`(가중치 다운로드 URL과 README의 라이선스 문구), `adefossez/HTDemucs-ft` Hugging Face, BS-RoFormer viperx 1297의 원 배포처(audio-separator 모델 목록의 다운로드 URL을 따라간 저장소). 미러 README는 근거로 쓰지 않는다.
- [ ] **Step 2:** `MODELS.md`에 모델별로 [확인한 URL, 그 문구 인용, 판단(상업 가능 / 불가 / 불명)]을 적는다. 불명이면 "불명"으로 남긴다(추측 금지).
- [ ] **Step 3:** D1 대표 결정을 `decisions.md`에 적고 커밋한다.

---

### Task 2: 워커용 DB 함수와 생존 신호

**Files:**
- Create: `supabase/migrations/<타임스탬프>_worker.sql` (`npx.cmd supabase migration new worker`로 이름 생성)
- Modify: `web/scripts/verify-rls.mjs` (워커 검증 블록 추가)

**Interfaces:**
- Produces (모두 `security definer`, `set search_path = ''`, `service_role`만 execute):
  - `claim_next_job() returns setof jobs`: 가장 오래된 `queued` 1행을 `for update skip locked`로 잡아 `status='processing'`, `started_at=now()`로 바꾸고 그 행을 돌려준다. 없으면 0행.
  - `complete_job(p_job_id uuid, p_output_paths jsonb, p_report jsonb) returns void`: `processing`인 행만 `done`, `finished_at=now()`로 바꾼다. 행이 없으면 아무것도 안 한다.
  - `fail_job(p_job_id uuid, p_error text) returns void`: `processing`인 행만 `failed`, `error`, `finished_at`으로 바꾸고, 같은 트랜잭션에서 `profiles.credits += 1`, `credit_ledger(user_id, +1, 'job_refund', job_id)`를 넣는다. 행이 없거나 이미 끝난 작업이면 아무것도 안 한다(두 번 환불 금지).
  - `requeue_stale_jobs() returns int`: 모든 `processing`을 `queued`로, `started_at=null`. 바뀐 행 수를 돌려준다(워커가 하나뿐이라 시작 시점의 processing은 모두 끊긴 작업).
  - `expired_jobs(p_limit int default 100) returns setof jobs`: `expires_at < now()`이고 `files_deleted_at is null`인 행.
  - `mark_files_deleted(p_job_id uuid) returns void`: `files_deleted_at = now()`.
  - 컬럼 추가: `jobs.files_deleted_at timestamptz`.
  - 표 `worker_status(id int primary key check (id = 1), last_seen timestamptz not null)`: 1행 시드. `authenticated`는 select만(RLS `using (true)`). 워커는 service role로 upsert한다. 4단계 화면이 "처리기 꺼짐"과 예상 시간을 보여 줄 때 쓴다.

- [ ] **Step 1: verify-rls.mjs에 실패하는 검증을 추가한다** (기존 `check` 형식, 번호 9~14)
  - 9: 일반 사용자 A가 `rpc("claim_next_job")`, `rpc("fail_job", …)`, `rpc("requeue_stale_jobs")`를 호출하면 모두 오류.
  - 10: admin이 `claim_next_job` 호출 → A의 queued 작업이 `processing`으로 돌아온다. 다시 호출하면 그 작업은 안 나온다.
  - 11: admin이 `fail_job(job, '테스트 실패')` → A가 보는 status는 `failed`, 크레딧 +1, 원장에 `job_refund` 1행. 같은 호출을 다시 하면 크레딧이 그대로다.
  - 12: 새 작업 claim → `requeue_stale_jobs()`가 1 이상을 돌려주고 status가 `queued`.
  - 13: claim → `complete_job(job, {"mr_restored_mp3": "…"}, {"ok": true})` → A가 보는 status `done`, `output_paths` 일치.
  - 14: 없는 uuid로 `complete_job`/`fail_job` → 오류 없음. A가 `worker_status`를 읽을 수 있고, update는 실패.
- [ ] **Step 2:** `npm.cmd run verify:rls` → 9~14 FAIL (함수 없음).
- [ ] **Step 3:** 마이그레이션을 쓰고 `npx.cmd supabase db push --remote --dry-run` → 확인 후 `--yes`로 적용 (저장소 루트에서).
- [ ] **Step 4:** `npm.cmd run verify:rls` → 1~14 모두 PASS.
- [ ] **Step 5:** 커밋.

---

### Task 3: 엔진 준비 — ffmpeg 오류 메시지

**Files:**
- Modify: `engine/src/mrengine/audio_io.py`
- Test: `engine/tests/test_audio_io.py`

**Interfaces:**
- Produces: `class AudioDecodeError(RuntimeError)` in `mrengine.audio_io`. `load_audio`가 ffprobe/ffmpeg 실패, 또는 오디오 스트림이 없을 때 이 오류를 낸다. 메시지에 ffmpeg stderr 마지막 500자를 담는다.

- [ ] **Step 1: 실패하는 테스트**
```python
def test_load_audio_garbage_mp3_raises_decode_error(tmp_path):
    p = tmp_path / "fake.mp3"
    p.write_bytes(b"this is not audio" * 100)
    with pytest.raises(AudioDecodeError) as e:
        load_audio(p)
    assert str(e.value)  # ffmpeg/ffprobe가 남긴 메시지가 비어 있지 않다
```
- [ ] **Step 2:** `.venv/Scripts/python -m pytest tests/test_audio_io.py -k garbage -v` → FAIL (`CalledProcessError`나 `ValueError`).
- [ ] **Step 3:** `_channels`와 `load_audio`의 `subprocess.run`에서 `CalledProcessError`를 잡아 `AudioDecodeError(stderr[-500:])`로 바꾼다. ffprobe 출력이 비어 있으면(오디오 스트림 없음) 그것도 `AudioDecodeError`.
- [ ] **Step 4:** `.venv/Scripts/python -m pytest -m "not gpu"` → 전부 PASS.
- [ ] **Step 5:** 커밋.

참고: Phase 1 진입 조건의 '작업별 work_dir'은 워커가 한 번에 한 곡만 처리하고 작업마다 새 임시 폴더를 쓰므로(Task 4) 해결된 것으로 todo에 기록한다. 잔여 스캔 비용과 메모리는 이번 범위 밖이다(감사 권고: 출시 우선).

---

### Task 4: 작업 한 건 처리 (`process_one`)

**Files:**
- Create: `engine/src/mrengine/worker/__init__.py`, `engine/src/mrengine/worker/store.py`, `engine/src/mrengine/worker/process.py`
- Modify: `engine/pyproject.toml` (optional-dependencies `worker = ["supabase", "python-dotenv"]`)
- Test: `engine/tests/test_worker_process.py` (가짜 store, 가짜 엔진. GPU·네트워크 없음)

**Interfaces:**
- Produces (`mrengine.worker.store`):
  - `@dataclass Job: id: str; user_id: str; input_path: str; original_name: str`
  - `class JobStore(Protocol)`: `claim() -> Job | None`, `complete(job_id: str, output_paths: dict[str, str], report: dict) -> None`, `fail(job_id: str, error: str) -> None`, `requeue_stale() -> int`, `heartbeat() -> None`, `download_input(path: str, dest: Path) -> None`, `upload_result(path: str, src: Path, content_type: str) -> None`, `expired(limit: int) -> list[Job]`, `delete_files(job: Job) -> None`, `mark_files_deleted(job_id: str) -> None`
  - `class SupabaseJobStore(JobStore)`: `__init__(self, url: str, service_key: str)`. RPC는 Task 2 함수, 파일은 `uploads`/`results` 버킷. `delete_files`는 `uploads/{input_path}`와 `results/{user_id}/{job_id}/` 아래 파일을 지운다. 이 클래스는 단위 테스트하지 않고 Task 6 실제 실행으로 확인한다.
  - `MAX_UPLOAD_BYTES = 50 * 1024 * 1024`
- Produces (`mrengine.worker.process`):
  - `EngineFn = Callable[[Path, Path], dict]` (입력 파일, 출력 폴더 → report dict. 출력 폴더에 `mr_restored.wav/.mp3`, `mr_baseline.wav/.mp3`, `report.json`이 생긴다 — `run_pipeline`과 같은 계약)
  - `process_one(store: JobStore, engine: EngineFn, tmp_root: Path) -> str | None`: 작업을 하나 claim해서 처리한다. claim할 작업이 없으면 `None`, 있으면 job id. 순서: `tmp_root/{job_id}/` 폴더(ASCII) → `download_input`을 `input{확장자}`로 → `engine(input, out)` → 업로드 → `complete`. 어떤 단계의 예외든 `fail(job_id, 사용자 문구)`로 바꾸고 예외를 다시 던지지 않는다. 끝나면 작업 폴더를 지운다.
  - 업로드 목록과 `output_paths` 키: `mr_restored_mp3`, `mr_restored_wav`, `mr_baseline_mp3`, `report` (`report.json`). 경로는 `{user_id}/{job_id}/{파일 이름}`.
  - 큰 WAV: `.wav`가 `MAX_UPLOAD_BYTES`를 넘으면 같은 오디오를 FLAC(`soundfile`, 16-bit)로 바꿔 `mr_restored.flac`로 올린다. 키는 `mr_restored_wav` 대신 `mr_restored_flac`.
  - 사용자 문구: `AudioDecodeError` → "오디오 파일을 읽을 수 없습니다. 다른 파일로 다시 시도해 주세요." 그 밖의 오류 → "처리 중 오류가 발생했습니다. 크레딧은 돌려드렸습니다."

- [ ] **Step 1: 실패하는 테스트** (`FakeStore`는 메모리 dict로 claim 대기열·업로드·호출 기록을 갖는다. `fake_engine`은 출력 폴더에 작은 파일 5개를 쓴다)
  - `test_process_one_no_job_returns_none`: 빈 대기열 → `None`, store 호출은 claim뿐.
  - `test_process_one_success_uploads_and_completes`: 업로드 경로 4개가 모두 `"{user}/{job}/"`로 시작한다. `complete`의 `output_paths` 키 = `{"mr_restored_mp3","mr_restored_wav","mr_baseline_mp3","report"}`. `fail` 호출 0회. `tmp_root/{job}`이 남아 있지 않다.
  - `test_process_one_engine_error_fails_and_refunds`: 엔진이 `AudioDecodeError("x")` → `fail` 1회, 문구가 "오디오 파일을 읽을 수 없습니다"로 시작, `complete` 0회, 함수가 예외 없이 job id를 반환.
  - `test_process_one_download_error_fails`: `download_input`이 `OSError` → `fail` 1회, 문구 "처리 중 오류가 발생했습니다. 크레딧은 돌려드렸습니다."
  - `test_upload_large_wav_as_flac`: `MAX_UPLOAD_BYTES`를 monkeypatch로 1000으로 낮추고, 엔진이 2000바이트 넘는 실제 WAV(0.1초 사인파)를 쓴다 → `mr_restored.flac` 업로드, 키 `mr_restored_flac`, `mr_restored_wav` 키 없음.
  - `test_process_one_unicode_name_uses_ascii_tmp`: `original_name="#13 낡은 침대.mp3"`, `input_path="{user}/{job}/input.mp3"` → 엔진이 받은 입력 경로의 이름이 `input.mp3`.
- [ ] **Step 2:** `.venv/Scripts/python -m pytest tests/test_worker_process.py -v` → FAIL (모듈 없음).
- [ ] **Step 3:** `store.py`(Job, JobStore, MAX_UPLOAD_BYTES. SupabaseJobStore는 Task 5에서)와 `process.py`를 구현한다.
- [ ] **Step 4:** 테스트 PASS, 전체 `-m "not gpu"` PASS.
- [ ] **Step 5:** 커밋.

---

### Task 5: 워커 루프, Supabase 연결, 24시간 삭제

**Files:**
- Modify: `engine/src/mrengine/worker/store.py` (`SupabaseJobStore`)
- Create: `engine/src/mrengine/worker/main.py`, `engine/.env.example`, `engine/run_worker.bat`
- Test: `engine/tests/test_worker_loop.py`

**Interfaces:**
- Consumes: Task 4의 `JobStore`, `process_one`, `EngineFn`.
- Produces (`mrengine.worker.main`):
  - `cleanup_expired(store: JobStore, limit: int = 100) -> int`: 만료 작업마다 `delete_files` → `mark_files_deleted`. 한 작업이 실패해도 다음으로 간다. 지운 작업 수를 반환.
  - `run_loop(store: JobStore, engine: EngineFn, tmp_root: Path, *, poll_s: float = 15.0, cleanup_every_s: float = 3600.0, max_iterations: int | None = None, sleep: Callable[[float], None] = time.sleep) -> None`: 시작할 때 `requeue_stale()`을 한 번 부른다. 반복: `heartbeat()` → `process_one` → 작업이 없었으면 `sleep(poll_s)`. 마지막 정리 뒤 `cleanup_every_s`가 지났으면 `cleanup_expired`. store 호출이 예외를 내면 로그를 남기고 `sleep(poll_s)` 뒤 계속한다. `max_iterations`는 테스트용.
  - `build_engine() -> EngineFn`: `DEFAULT_MODELS`로 `AudioSeparatorBackend`를 **한 번만** 만들고(모델 로드), `run_pipeline(input, out, separators, PipelineConfig(strength=1.0, ensemble_method="avg"))`을 부르는 함수를 반환한다. 분리기 work_dir = `tmp_root/_sep`.
  - `main() -> int`: `engine/.env`를 읽는다(`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, 선택 `WORKER_TMP`, 기본 `engine/out/worker`). `python -m mrengine.worker.main`으로 실행. 로그는 콘솔과 `engine/out/worker/worker.log`.
  - `run_worker.bat`: `engine/.venv/Scripts/python -m mrengine.worker.main` (더블클릭 실행용).

- [ ] **Step 1: 실패하는 테스트**
  - `test_loop_requeues_stale_once_at_start`: `max_iterations=3` → `requeue_stale` 1회, `heartbeat` 3회.
  - `test_loop_sleeps_only_when_idle`: 대기열 2건 + `max_iterations=3` → `sleep` 호출 1회(세 번째 반복에서만).
  - `test_loop_survives_store_error`: 첫 `heartbeat`가 `ConnectionError` → 예외 없이 끝나고 다음 반복에서 처리가 이어진다.
  - `test_cleanup_expired_continues_after_failure`: 만료 2건 중 첫 건의 `delete_files`가 예외 → 반환 1, 둘째 건은 `mark_files_deleted` 호출됨.
  - `test_loop_runs_cleanup_on_schedule`: 가짜 시계로 `cleanup_every_s=0` → 매 반복 `expired` 호출.
- [ ] **Step 2:** FAIL 확인.
- [ ] **Step 3:** `main.py`를 구현한다. `SupabaseJobStore`를 구현할 때는 설치된 supabase-py의 실제 시그니처(`create_client`, `.rpc().execute()`, `.storage.from_().download/upload/remove/list`)를 `help()`로 확인한다. 업로드는 `upsert` 켬(재시도 대비).
- [ ] **Step 4:** `pip install -e ".[gpu,worker]"` 후 CUDA torch 재설치(CLAUDE.md 주의)와 CUDA 확인. 전체 `-m "not gpu"` PASS.
- [ ] **Step 5:** 커밋.

---

### Task 6: 실제 끝에서 끝까지 확인

**Files:**
- Modify: `docs/STATE.md` (워커 실행 방법 3줄), `todo.md`

- [ ] **Step 1:** 대표가 `engine/.env`에 `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`를 넣는다(`web/.env.local`과 같은 값).
- [ ] **Step 2:** `run_worker.bat` 실행 → 로그에 "모델 로드 완료", 대기열 상태. 12-02에 대표가 올린 대기 작업 2건이 처리되기 시작한다.
- [ ] **Step 3:** 처리 뒤 확인: `jobs.status = done`, `output_paths` 4개, Supabase Storage `results/{user}/{job}/`에 파일이 있다. 받은 `mr_restored.mp3`를 들었을 때 Phase 0 결과와 같은 품질이고, 길이·채널이 원본과 같다(ffprobe).
- [ ] **Step 4:** 실패 경로: 확장자만 mp3인 텍스트 파일을 배포 URL에서 올린다 → `failed`, 사용자 문구, 크레딧 원래대로.
- [ ] **Step 5:** 중단 경로: 처리 중에 워커 창을 닫고 다시 실행 → 같은 작업을 다시 처리해 `done`.
- [ ] **Step 6:** 삭제 경로: 테스트 작업 하나의 `expires_at`을 대시보드 SQL로 과거로 바꾸고, `cleanup_every_s`가 지나거나 워커를 재시작 → 그 작업의 uploads·results 파일이 없어지고 `files_deleted_at`이 찍힌다.
- [ ] **Step 7:** STATE.md(실행 방법: `engine/run_worker.bat`, 로그 위치, 곡당 처리 시간 실측), todo.md(3단계 체크, 진입 조건 중 work_dir·ffmpeg stderr 체크) 갱신, 커밋, main 병합, push.

## 3단계 완료 기준
배포 URL에서 올린 실제 곡이 대표 PC 워커로 처리되어 `done`이 되고, 결과 파일이 `results`에 있다. 깨진 파일은 `failed` + 환불. 중단된 작업은 재시작 시 다시 처리된다. 만료 파일이 지워진다. `verify:rls` 1~14, `pytest -m "not gpu"` 모두 통과. 결과 화면(재생·다운로드)은 4단계.
