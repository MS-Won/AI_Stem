# CLAUDE.md

> **언어 규칙(최우선): 대표(사용자)에게 보내는 모든 답변은 한국어로만 쓴다.** 도구 출력·서브에이전트 보고서가 영어여도 답변은 한국어로 옮겨 쓴다. 코드·경로·명령어만 원문 그대로 둔다. 답변을 내보내기 전에 언어를 한 번 확인한다.

## 세션 시작 시
**먼저 `docs/STATE.md`를 읽어라.** 현재 진행 상황과 다음 할 일이 거기 있다.
- 맨 위 `## 대표 확인`의 대기 중인 결정부터 대표(사용자)에게 묻는다.
- 메인 세션은 MS Audio의 **기획실**이다. 부서와 흐름은 `docs/company/README.md`. 출시가 가장 중요하다.

## 프로젝트
MS Audio(가칭). 합창이 있는 곡에서 합창 구간까지 꽉 찬 MR(반주)을 만드는 웹툴. 엔진은 Python `mrengine` (`engine/`), 웹은 `web/` (Phase 1).

## 문서 지도
- 설계: `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md`
- 계획: `docs/superpowers/plans/2026-11-24-phase0-mr-engine.md`
- 로드맵: `docs/company/roadmap.md`
- 현재 상태: `docs/STATE.md`
- 할 일: `todo.md`
- 운영 체계 설계: `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md`, 조직·흐름 요약: `docs/company/README.md`
- 대표 보고서: `docs/company/reports/`, 결정 기록: `docs/company/decisions.md`

## 환경
- Python 3.12, 가상환경 `engine/.venv` (git 제외). ffmpeg/ffprobe는 PATH에 있어야 한다.
- 테스트: `engine/`에서 `.venv/Scripts/python -m pytest` (GPU 없이: `-m "not gpu"`)
- 설치: `pip install -e ".[gpu]" pytest`
- PyTorch CUDA 확인: `.venv/Scripts/python -c "import torch;print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"`
  기대 출력: `True NVIDIA GeForce RTX 3060`
- **주의**: `pip install -e ".[gpu]"`는 CPU 전용 torch를 깐다. 설치 직후 CUDA 휠로 교체해야 한다:
  `.venv/Scripts/python -m pip install --force-reinstall --no-deps torch torchvision --index-url https://download.pytorch.org/whl/cu130`
  (검증 버전: torch 2.14.1+cu130, 드라이버 610.88, audio-separator 0.48.0)

## 함정 (반드시 지킬 것)
- 오디오 배열은 `np.ndarray` float32 `(channels, samples)`, 44100Hz. 모노 입력을 받고 출력 채널 수는 입력을 따른다.
- 출력 길이는 입력 길이와 정확히 같다 (길면 자르고 짧으면 0으로 채움).
- **반목표 A1**: 복구는 원곡 믹스에 있는 정보만 쓴다. 생성 모델로 채우지 않는다. 어떤 시간-주파수 칸에서도 MR 크기가 원곡 믹스 크기를 넘지 않는다.
- 출력은 WAV 16-bit 44.1kHz + MP3 320kbps, 최종 피크 -1 dBFS 이하.
- `Test AR/` 음원, `engine/out/`, `engine/models/`는 절대 커밋하지 않는다.
- 경로에 한글과 `#`가 있다 (예: `#13 낡은 침대.mp3`). 외부 도구에는 ASCII 임시 이름을 쓴다.
- 외부 라이브러리 API는 계획서 예시를 믿지 말고 설치된 버전의 실제 시그니처를 확인한다.

## 작업 규칙
- TDD: 실패하는 테스트 먼저. pytest가 통과한 뒤에만 커밋한다.
- 커밋 메시지는 한국어로, 왜 그렇게 했는지를 남긴다.
- 작업이 끝나면 `docs/STATE.md`와 `todo.md`를 갱신한다.
- 큰 작업 단위(계획서 하나, 또는 하루 작업)가 끝나면: `auditor` 점검 → 대표 보고서 → `decisions.md`·STATE.md·todo.md 갱신 → 커밋 → **push** (평일 아침 예약 알림이 GitHub main을 읽는다).
- 오래 걸리는 작업이 끝나거나 대표 결정이 필요해지면 푸시 알림을 보낸다.

## Progress (2026-12-03 새벽)
- **완료:** Phase 1 웹 MVP 0~5단계(대표 청취 통과). **Beta 운영 중** https://ai-stem.vercel.app : 로그인 없이 익명 사용, 크레딧 무제한(동시 대기 3곡), 결과 A/B·다운로드, 품질 피드백, 대표용 `/admin`, Vercel Analytics(대시보드에서 Enable 필요), 새 랜딩 문구. 만료 파일 삭제는 PC 워커 + 서버 예약(pg_cron → Edge Function `cleanup-expired`, 매시 17분) 둘 다. 파일 삭제 시 원래 이름 삭제, 기록 1년 보관. 법무팀(`legal`) 신설. main 최신 `7562309` 이후(브랜치 `beta-mode`).
- **대표 결정 대기(다음 세션에 먼저 물을 것):**
  1. 모델 교체 청취 판정: 앱으로 보낸 A 지금/B 새 모델(Kim Mel-Band RoFormer + UVR-MDX-NET-Inst_HQ_4, MIT)/C Gaudio — B가 A 이상이면 `engine/src/mrengine/separate.py` `DEFAULT_MODELS` 교체 → 테스트 → 워커 재시작 → `engine/MODELS.md`·화면 출처 표기 갱신. 새 조합은 약 5배 빠름(낡은 침대 639초→118초). 근거 `docs/company/research/2026-12-03-licensed-models.md`.
  2. Beta 문서 3종 게시(`docs/company/legal/beta-docs/`): 자리표시자 `{{CONTACT_EMAIL}}`, `{{OWNER_NAME}}`, `{{CONTACT_PHONE}}`, `{{POSTAL_ADDRESS}}` 채울 값(업무용 주소·번호는 사업자등록 때, 우선 이메일만 넣을지), Supabase 리전, 만 14세 미만 금지 문구. 게시는 `/terms` `/privacy` `/copyright` 페이지 + 하단 링크로.
  3. Gaudio API 영업 문의/무료 크레딧 시험 여부(3일 보관 문제) — `docs/company/legal/2026-12-03-gaudio-api-terms.md`.
- **남은 작은 일:** 워커 로그에 원래 파일 이름이 남음(문서 약속과 어긋남 → 로그에서 이름 빼기), 익명 계정 정리 정책, 권리자 요청 삭제 표시. Minor 목록은 `todo.md`. 나중에: 다국어(언어 선택).
- **확정된 결정(다시 묻지 말 것):** 이미 출시로 간주, Beta는 무제한·로그인 불필요 / 음원은 24시간만 보관 / 연구용 기록은 파일 이름 없이 1년 / Beta 공지는 대표가 직접(추적 안 함) / 사업자등록 빠르게 시작 / 라이선스 분명한 모델로 교체(지출은 대표와 함께) / 랜딩 문구는 비교 주장 없이 / 품질·속도 연구 상시 / 한 번에 한 PC, 시작 시 git fetch / 테스트 곡은 `engine/scripts/enqueue_test.py` / **답변은 한국어만**.
- **운영 메모:** 워커 `engine/run_worker.bat`(단일 실행 잠금, 지금 이 PC 백그라운드에서 실행 중 — 세션을 닫아도 계속 도는지 확인하고 아니면 bat 실행). `npm run verify:rls`는 워커를 끄고 1분 뒤에만(Beta 스위치를 잠시 껐다 되돌림). DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only "..."`. Edge Function 배포는 `--use-api --yes`.
