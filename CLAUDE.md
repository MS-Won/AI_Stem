# CLAUDE.md

> **언어 규칙(최우선): 대표(사용자)에게 보내는 모든 답변은 한국어로만 쓴다.** 도구 출력·서브에이전트 보고서가 영어여도 답변은 한국어로 옮겨 쓴다. 코드·경로·명령어만 원문 그대로 둔다. 답변을 내보내기 전에 언어를 한 번 확인한다.

## 세션 시작 시
**먼저 `docs/STATE.md`를 읽어라.** 현재 진행 상황과 다음 할 일이 거기 있다.
- 맨 위 `## 대표 확인`의 대기 중인 결정부터 대표(사용자)에게 묻는다.
- 메인 세션은 MS Audio의 **기획실**이다. 부서와 흐름은 `docs/company/README.md`. 출시가 가장 중요하다.

## 프로젝트
**Ladida Lab**(대표 확정 2026-12-03, 이전 가칭 MS Audio. 회사·서비스 이름 하나로, 도메인 https://ladidalab.com 연결 완료 12-03). 합창이 있는 곡에서 합창 구간까지 꽉 찬 MR(반주)을 만드는 웹툴. 엔진은 Python `mrengine` (`engine/`), 웹은 `web/` (Phase 1).

## 문서 지도
- 설계: `docs/superpowers/specs/2026-11-24-choir-mr-mvp-design.md`
- 계획: `docs/superpowers/plans/2026-11-24-phase0-mr-engine.md`
- 로드맵: `docs/company/roadmap.md`
- 현재 상태: `docs/STATE.md`
- 할 일: `todo.md`
- 운영 체계 설계: `docs/superpowers/specs/2026-11-26-ms-audio-org-design.md`, 조직·흐름 요약: `docs/company/README.md`
- 청음실(대표가 귀가 되는 청취 루프): `listening/README.md` — 음원은 커밋 금지, 판정 문서만 커밋. 비효율 신호는 즉시 대표에게 보고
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
- **완료:** Phase 1 웹 MVP 0~5단계(대표 청취 통과). **Beta 운영 중** https://ai-stem.vercel.app : 로그인 없이 익명 사용, 크레딧 무제한(동시 대기 3곡), 결과 A/B·다운로드, 품질 피드백, 대표용 `/admin`, Vercel Analytics(대시보드에서 Enable 필요), 새 랜딩 문구. 만료 파일 삭제는 PC 워커 + 서버 예약(pg_cron → Edge Function `cleanup-expired`, 매시 17분) 둘 다. 파일 삭제 시 원래 이름 삭제, 기록 1년 보관. 법무팀(`legal`) 신설. **모델 교체 완료(12-03 아침, MIT 조합, 약 5배 빠름). Beta 문서 3종 게시(`/terms` `/privacy` `/copyright`, 원문 `web/content/legal/`).** main 최신 `7562309` 이후(브랜치 `beta-mode`).
- **대표 결정 대기:** 없음.
- **남은 작은 일:** 워커 로그에 원래 파일 이름이 남음(문서 약속과 어긋남 → 로그에서 이름 빼기), 익명 계정 정리 정책, 권리자 요청 삭제 표시. Minor 목록은 `todo.md`. 나중에: 다국어(언어 선택).
- **확정된 결정(다시 묻지 말 것):** 이미 출시로 간주, Beta는 무제한·로그인 불필요 / 음원은 24시간만 보관 / 연구용 기록은 파일 이름 없이 1년 / Beta 공지는 대표가 직접(추적 안 함) / 사업자등록 빠르게 시작 / 라이선스 분명한 모델로 교체(지출은 대표와 함께) / 랜딩 문구는 비교 주장 없이 / 품질·속도 연구 상시 / 한 번에 한 PC, 시작 시 git fetch / 테스트 곡은 `engine/scripts/enqueue_test.py` / Gaudio API는 쓰지 않고 우리 모델을 발전시킴(Gaudio는 비교 기준) / 문서 연락처 xellos0304@gmail.com, 만 14세 미만 금지는 약관에만 조용히 / Supabase 서울 리전 이전은 결제 전(대표는 대전) / 이름 Ladida Lab(ladidalab.com) / **답변은 한국어만**.
- **운영 메모:** 워커 `engine/run_worker.bat`(단일 실행 잠금, 지금 이 PC 백그라운드에서 실행 중 — 세션을 닫아도 계속 도는지 확인하고 아니면 bat 실행). `npm run verify:rls`는 워커를 끄고 1분 뒤에만(Beta 스위치를 잠시 껐다 되돌림). DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only "..."`. Edge Function 배포는 `--use-api --yes`.
