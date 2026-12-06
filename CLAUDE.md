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

## Progress (2026-12-06 저녁)
- **다음 세션은 `docs/STATE.md` 맨 위 '다음 세션 먼저' 5개부터.** 로컬 커밋만 남은 백그라운드 작업(가이드 도식, 음량 출렁임 연구) 확인 → push.
- 운영 중: https://ladidalab.com Beta(무제한, 로그인 불필요), MR + **Stem 4트랙(12-06)**, 품질 분석 1단계, 가이드 6편(한/영).
- 대표 결정 대기: 로고·기능 아이콘 시안 선택(L1~L3, I1~I3, 추천 L2+I1), 음량 출렁임 라운드 청취.
- **확정된 결정(다시 묻지 말 것):** 기존 목록 + 유튜브 추출 안 함 / 업로드 가이드 3줄 / Stem은 복구 MR을 4트랙으로, 저장소 70% 넘으면 Stem만 건너뜀 / Demucs는 Beta만, 결제 전 교체(품질 중요) / 반복 채우기 접음 / 네이버 블로그 안 만듦(지식iN·카페·좁은 광고, 해외 도구 모음·Reddit·PH) / 마케팅은 대표 할 일을 하나씩 안내 / 링크는 Start-Process로 열어 줌(터미널 클릭 안 됨) / **답변은 한국어만**.
- 운영 메모: 워커 `engine/run_worker.bat`(htdemucs 상주). verify-rls는 워커 끄고 1분 뒤. DB 조회는 PowerShell `npx.cmd supabase db query --remote --read-only`.
