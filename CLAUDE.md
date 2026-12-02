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

## Progress (2026-12-03)
- **완료(이번 세션, 12-02~03):** Phase 1 2단계(Supabase 원격 적용·Google 로그인·업로드, Vercel 배포 https://ai-stem.vercel.app), 다른 PC의 11-29 3박스 랜딩과 병합, 3단계(대표 PC 워커 `engine/src/mrengine/worker/`, `engine/run_worker.bat`, 실패 환불·재처리·24시간 삭제, 리뷰 Important 6개 반영), 4단계(작업 화면·결과 A/B 화면, 리뷰 Important 4개 반영, 대표 확인). main 최신은 `cf6a718` 이후. 로드맵 `docs/company/roadmap.md`.
- **진행 중:** 5단계 QA. 웹 테스트 43·빌드·린트, 엔진 82, 배포 응답, anon 접근 차단 모두 통과. 남은 것: 대표가 올린 "13 낡은 침대를 타고"(job `0f8103af-8d42-4ddf-8d3d-db59974e69b4`, 12-03 00:29 시작)의 결과 파일 형식 확인(길이·채널 원본과 같음, WAV 44.1k 16-bit, MP3 320k, 피크 -1dBFS 이하)과 **대표 청취 판정** → 통과하면 Phase 1 완료 보고서·감사·push → 무료 Beta 출시.
- **남은 일:** 대표 결정 대기 4건(`docs/company/reports/2026-12-03-stage3.md`: 사업자등록 시작, Beta 사용자 유입처 1곳, 랜딩 A/B 데모 보류, 테스트 크레딧 100 되돌리기 시점). 출시 후 Phase 2: 결제 → 볼륨 밸런싱 → 악기 분리. 미룬 Minor는 `todo.md`.
- **확정된 결정(다시 묻지 말 것):** 무료 Beta 먼저·결제는 직후 / 품질·속도 연구는 상시 트랙이지만 12-10 QA 전 엔진 코드 금지 / 모델 라이선스 불명 → Beta는 현재 모델, 결제 전 확정 / 50MB 넘는 WAV는 FLAC, FLAC도 넘으면 MP3만 / mute 재설계는 QA 후 / /stem·/balance는 12-10까지 동결 / 한 번에 한 PC 작업, 시작 시 git fetch / 테스트 곡은 `engine/scripts/enqueue_test.py`로 직접 넣기(레미제라블 폴더) / 답변은 한국어만.
- **운영 메모:** 워커는 이 세션 백그라운드 또는 `engine/run_worker.bat`으로 실행(단일 실행 잠금). `npm run verify:rls`는 워커를 끄고 1분 뒤에만. DB 조회는 PowerShell에서 `npx.cmd supabase db query --remote --read-only "..."`. Windows에서는 `npx.cmd`/`npm.cmd`.
